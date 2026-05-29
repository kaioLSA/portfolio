# HTB Machine: Anthem
**IP:** 10.81.149.17
**Dificuldade:** Easy
**OS:** Windows (Server 2019 - Build 10.0.17763)
**Data:** 2026-05-24

---

## Sumario Executivo

A maquina Anthem e um servidor Windows rodando um blog baseado no CMS Umbraco (plugin Articulate).
A enumeracao da web revelou informacoes sensiveis expostas publicamente: uma senha no robots.txt,
o dominio e nome do site no HTML, o email e nome do administrador nos posts do blog,
e o nome do administrador inferido a partir de um poema classico.

Quatro flags foram encontradas escondidas no codigo HTML das paginas publicas do site,
distribuidas em meta tags, atributos de campos de formulario e links de perfil de autor.

---

## Respostas - Tarefa 1

| # | Pergunta | Resposta |
|---|----------|----------|
| 1 | Porta do servidor web | **80** |
| 2 | Porta do servico de area de trabalho remota | **3389** |
| 3 | Senha possivel encontrada em paginas de webcrawler | **UmbracoIsTheBest!** |
| 4 | CMS utilizado | **Umbraco** |
| 5 | Dominio do site | **Anthem.com** |
| 6 | Nome do Administrador | **Solomon Grundy** |
| 7 | Email do administrador | **SG@anthem.com** |

---

## Flags - Tarefa 2

| Flag | Valor | Formato | Local onde foi encontrada |
|------|-------|---------|--------------------------|
| Flag 1 | `THM{L0L_WH0_US3S_M3T4}` | `***{3_3_4_4}` | Meta tag `og:description` do post "We are hiring" |
| Flag 2 | `THM{G!T_G00D}` | `***{3_4}` | Atributo `placeholder` do campo de busca (presente em todas as paginas) |
| Flag 3 | `THM{L0L_WH0_D15}` | `***{3_3_3}` | Atributo `href` do link Website na pagina de perfil de Jane Doe |
| Flag 4 | `THM{AN0TH3R_M3TA}` | `***{7_4}` | Meta tag `og:description` do post "A cheers to our IT department" |

---

## Reconhecimento

### Localizacao da Chave PEM e Configuracao do Ambiente

```
Chave PEM: [PEM_KEY_CENSURADO]
Servidor Kali: [KALI_SERVER_CENSURADO]
VPN: [VPN_CONFIG_CENSURADO]
```

Passos de conexao:
```bash
# Upload do OVPN para o Kali
scp -i "[PEM_KEY_CENSURADO]" \
    "C:/Users/roger/Downloads/[VPN_CONFIG_CENSURADO]" \
    [KALI_SERVER_CENSURADO]:/home/kali/htb.ovpn

# Instalacao do OpenVPN (necessario no servidor)
sudo apt-get install -y openvpn

# Conexao VPN
sudo /usr/sbin/openvpn --config /home/kali/htb.ovpn --daemon --log /tmp/vpn.log
```

Resultado da interface tun0 apos conexao VPN:
```
3: tun0: <POINTOPOINT,NOARP,UP,LOWER_UP> mtu 1380
    inet 192.168.235.250/17 brd 192.168.255.255 scope global tun0
```

---

## Nmap - Scan Inicial

### Comando executado:
```bash
nmap -Pn -sV -sC --top-ports 1000 10.81.149.17 -oA /home/kali/10.81.149.17/nmap/initial
```

### Resultado:
```
PORT     STATE SERVICE       VERSION
80/tcp   open  http          Microsoft HTTPAPI httpd 2.0 (SSDP/UPnP)
3389/tcp open  ms-wbt-server Microsoft Terminal Services
| rdp-ntlm-info:
|   Target_Name: WIN-LU09299160F
|   NetBIOS_Domain_Name: WIN-LU09299160F
|   NetBIOS_Computer_Name: WIN-LU09299160F
|   Product_Version: 10.0.17763
Service Info: OS: Windows; CPE: cpe:/o:microsoft:windows
```

### Scan de todas as portas:
```bash
nmap -Pn -p- --min-rate 5000 10.81.149.17 -oA /home/kali/10.81.149.17/nmap/allports
```
Resultado: Apenas portas 80 e 3389 abertas (mesmas do scan inicial).

---

## Enumeracao Web

### 1. Headers HTTP
```bash
curl -s -I http://10.81.149.17/
```
```
HTTP/1.1 200 OK
Cache-Control: private
Content-Type: text/html; charset=utf-8
```

### 2. robots.txt - SENHA ENCONTRADA
```bash
curl -s http://10.81.149.17/robots.txt
```
```
UmbracoIsTheBest!

# Use for all search robots
User-agent: *

# Define the directories not to crawl
Disallow: /bin/
Disallow: /config/
Disallow: /umbraco/
Disallow: /umbraco_client/
```

**Observacao:** A primeira linha do robots.txt contem a string "UmbracoIsTheBest!" que e uma senha potencial.
Alem disso, o arquivo revela que o CMS utilizado e o **Umbraco** (diretorio /umbraco/ exposto).

### 3. Homepage - Identificacao do Dominio
```bash
curl -s http://10.81.149.17/ | grep title
```
```html
<title>Anthem.com - Welcome to our blog</title>
```
Dominio identificado: **Anthem.com**

### 4. RSS Feed - Confirmacao do CMS
```bash
curl -s http://10.81.149.17/rss
```
```xml
<generator>Articulate, blogging built on Umbraco</generator>
```
CMS confirmado: **Umbraco** (com o plugin Articulate para blog)

### 5. Post "We are hiring" - Email encontrado
```bash
curl -s http://10.81.149.17/archive/we-are-hiring/
```
Conteudo relevante:
```
"send me your CV at JD@anthem.com"
```
Autor do post: **Jane Doe** | Email de contato: **JD@anthem.com**

**Padrao de email identificado:** iniciais do nome + sobrenome @ anthem.com
- Jane Doe = **JD**@anthem.com

### 6. Post "A cheers to our IT department" - Nome do Administrador
```bash
curl -s http://10.81.149.17/archive/a-cheers-to-our-it-department/
```
Conteudo do post:
```
Born on a Monday,
Christened on Tuesday,
Married on Wednesday,
Took ill on Thursday,
Grew worse on Friday,
Died on Saturday,
Buried on Sunday.
That was the end...
```

Este poema e o classico poema infantil britanico sobre **Solomon Grundy**.
O post foi escrito por Jane Doe em homenagem ao admin do site.

Autor do post conforme HTML:
```html
<h4>James Orchard Halliwell</h4>
```
(James Orchard Halliwell foi o pesquisador que coletou e publicou o poema de Solomon Grundy)

**Nome do Administrador:** **Solomon Grundy**

**Email do Administrador** (usando padrao identificado SG = Solomon Grundy):
**SG@anthem.com**

---

## Busca de Flags (Tarefa 2)

### Metodologia aplicada

Varredura sistematica de todas as paginas publicas do site, buscando o padrao `THM{...}`:

```bash
# Homepage
curl -s http://10.81.149.17/ | grep -o 'THM{[^}]*}'

# Posts do blog
curl -s http://10.81.149.17/archive/we-are-hiring/ | grep -o 'THM{[^}]*}'
curl -s http://10.81.149.17/archive/a-cheers-to-our-it-department/ | grep -o 'THM{[^}]*}'

# Perfil de autor
curl -s http://10.81.149.17/authors/jane-doe/ | grep -o 'THM{[^}]*}'
```

---

### FLAG 1: `THM{L0L_WH0_US3S_M3T4}`
**Formato:** `***{3_3_4_4}` — 3 letras { 3chars _ 3chars _ 4chars _ 4chars }
**Local:** Meta tag `og:description` no post "We are hiring"

Comando:
```bash
curl -s http://10.81.149.17/archive/we-are-hiring/ | grep -n 'THM{'
```
Saida:
```
13:<meta content="THM{L0L_WH0_US3S_M3T4}" property="og:description" />
```

Elemento HTML exato:
```html
<meta content="THM{L0L_WH0_US3S_M3T4}" property="og:description" />
```
Esta meta tag e invisivel no navegador — so aparece ao inspecionar o codigo fonte da pagina.

---

### FLAG 2: `THM{G!T_G00D}`
**Formato:** `***{3_4}` — 3 letras { 3chars _ 4chars }
**Local:** Atributo `placeholder` do campo de busca no cabecalho do site (presente em TODAS as paginas)

Comando:
```bash
curl -s http://10.81.149.17/ | grep -n 'THM{'
```
Saida:
```
51:        <input type="text" name="term" placeholder="Search... 	THM{G!T_G00D}" />
```

Elemento HTML exato:
```html
<input type="text" name="term" placeholder="Search...    THM{G!T_G00D}" />
```
A flag esta escondida apos varios caracteres de tabulacao no placeholder da caixa de busca.
Aparece visualmente vazia no navegador mas contem a flag no atributo HTML.

---

### FLAG 3: `THM{L0L_WH0_D15}`
**Formato:** `***{3_3_3}` — 3 letras { 3chars _ 3chars _ 3chars }
**Local:** Atributo `href` do link "Website" no perfil da autora Jane Doe

Comando:
```bash
curl -s http://10.81.149.17/authors/jane-doe/ | grep -n 'THM{'
```
Saida:
```
78:  <p>Website: <a href="THM{L0L_WH0_D15}">THM{L0L_WH0_D15}</a>
```

Elemento HTML exato:
```html
<p>Website: <a href="THM{L0L_WH0_D15}">THM{L0L_WH0_D15}</a></p>
```
A flag aparece tanto no href quanto no texto clicavel do link de website do perfil de Jane Doe.

---

### FLAG 4: `THM{AN0TH3R_M3TA}`
**Formato:** `***{7_4}` — 3 letras { 7chars _ 4chars }
**Local:** Meta tag `og:description` no post "A cheers to our IT department"

Comando:
```bash
curl -s http://10.81.149.17/archive/a-cheers-to-our-it-department/ | grep -n 'THM{'
```
Saida:
```
13:<meta content="THM{AN0TH3R_M3TA}" property="og:description" />
```

Elemento HTML exato:
```html
<meta content="THM{AN0TH3R_M3TA}" property="og:description" />
```
Assim como a Flag 1, esta escondida em uma meta tag OpenGraph invisivel ao usuario comum.

---

## Mapeamento de Flags aos Formatos

| Formato fornecido | Flag encontrada | Partes | Contagem |
|-------------------|-----------------|--------|----------|
| `***{3_3_4_4}` | `THM{L0L_WH0_US3S_M3T4}` | L0L / WH0 / US3S / M3T4 | 3+3+4+4 |
| `***{3_4}` | `THM{G!T_G00D}` | G!T / G00D | 3+4 |
| `***{3_3_3}` | `THM{L0L_WH0_D15}` | L0L / WH0 / D15 | 3+3+3 |
| `***{7_4}` | `THM{AN0TH3R_M3TA}` | AN0TH3R / M3TA | 7+4 |

---

## Informacoes do Sistema

- **OS:** Windows Server 2019 (Build 10.0.17763)
- **Hostname:** WIN-LU09299160F
- **Servicos expostos:** HTTP (80), RDP (3389)
- **CMS:** Umbraco com plugin Articulate

---

## Licoes Aprendidas

1. **robots.txt pode conter informacoes sensiveis** - nunca ignorar esse arquivo
2. **Posts de blog revelam informacoes OSINT valiosas** - emails, nomes, padroes organizacionais
3. **Poemas e referencias culturais podem ser pistas** - o poema de Solomon Grundy identifica o admin
4. **Padrao de email organizacional e dedutivel** - uma vez identificado o padrao, emails podem ser derivados
5. **CMS expostos em robots.txt** - diretorio /umbraco/ revelado explicitamente
6. **Umbraco em Windows** - combinacao comum em ambientes corporativos Microsoft
7. **Flags podem estar em meta tags OG** - og:description e og:title nao sao renderizadas visivelmente
8. **Flags podem estar em atributos HTML ocultos** - placeholder com tabulacoes, href com valores inesperados
9. **Grep por padrao THM{} e suficiente** - varrer todo o HTML com grep -o 'THM{[^}]*}' encontra todas as flags

## Ferramentas Utilizadas

- nmap 7.99 (port scanning e service detection)
- curl (enumeracao web manual e busca de flags)
- grep (extracao de flags por padrao regex)
- python3 (analise de formato das flags)
- SSH + SCP (acesso ao Kali e upload de arquivos)
- OpenVPN (conexao VPN HTB)
