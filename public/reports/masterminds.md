# HTB Machine: MasterMinds
**IP:** 10.80.186.182  
**Dificuldade:** Medium  
**OS:** Linux (Ubuntu — AttackBox TryHackMe)  
**Data:** 2026-05-24  

---

## Sumario Executivo

O desafio MasterMinds consiste na analise forense de tres capturas de pacotes (PCAPs) referentes ao comprometimento de tres maquinas Windows distintas na rede interna `192.168.75.0/24`. A investigacao foi conduzida com Brim/Zui e tshark, identificando tres familias de malware distintas: **Emotet**, **Redline Stealer** e **Phorphiex**.

Cada PCAP revela um vetor de ataque diferente, com infraestruturas C2 proprias e comportamentos de rede caracteristicos que permitiram a identificacao dos malwares via analise de trafego HTTP, DNS e alertas Suricata.

---

## Respostas - Infection1 (Emotet)

| # | Pergunta | Resposta |
|---|----------|----------|
| 1 | IP da vitima | **192.168.75.249** |
| 2 | Dominios com HTTP 404 | **cambiasuhistoria.growlab.es, www.letscompareonline.com** |
| 3 | Dominio + IP com response_body_len 1309 | **ww25.gocphongthe.com, 199.59.242.153** |
| 4 | DNS unicas para cab.myfkn.com | **7** |
| 5 | URI do bhaktivrind.com | **/cgi-bin/JBbb8/** |
| 6 | Servidor malicioso + executavel | **185.239.243.112, catzx.exe** |
| 7 | Nome do malware (VirusTotal) | **Emotet** |

---

## Respostas - Infection2 (Redline Stealer)

| # | Pergunta | Resposta |
|---|----------|----------|
| 1 | IP da vitima | **192.168.75.146** |
| 2 | IP das conexoes POST | **5.181.156.252** |
| 3 | Quantidade de conexoes POST | **3** |
| 4 | Dominio do binario | **hypercustom.top** |
| 5 | Binario + URI completa | **/jollion/apines.exe** |
| 6 | IP do dominio que hospeda o binario | **45.95.203.28** |
| 7 | IPs dos alertas Suricata | **192.168.75.146, 45.95.203.28** |
| 8 | Nome do stealer (URLhaus) | **Redline Stealer** |

---

## Respostas - Infection3 (Phorphiex)

| # | Pergunta | Resposta |
|---|----------|----------|
| 1 | IP da vitima | **192.168.75.232** |
| 2 | Dominios C2 (cronologico) | **efhoahegue.ru, afhoahegue.ru, xfhoahegue.ru** |
| 3 | IPs dos 3 dominios | **162.217.98.146, 199.21.76.77, 63.251.106.25** |
| 4 | DNS unicas para 1º dominio | **2** |
| 5 | Binarios baixados do 1º dominio | **5** |
| 6 | User-agent dos downloads | **Mozilla/5.0 (Macintosh; Intel Mac OS X 10.9; rv:25.0) Gecko/20100101 Firefox/25.0** |
| 7 | Total de conexoes DNS | **986** |
| 8 | Nome do worm (OSINT) | **Phorphiex** |

---

## Ambiente e Configuracao

```
Chave PEM:      [PEM_KEY_CENSURADO]
Servidor Kali:  [KALI_SERVER_CENSURADO]
VPN:            [VPN_CONFIG_CENSURADO]
PCAPs:          /home/ubuntu/Desktop/PCAPs/
```

---

## Ferramentas Utilizadas

- **Brim/Zui** — interface grafica com linguagem ZQL para analise de PCAP
- **tshark** — extracao de campos via linha de comando
- **VirusTotal** — identificacao de malware via dominios/hashes (Infection1)
- **URLhaus (abuse.ch)** — identificacao do stealer via dominio .top (Infection2)
- **ThreatFox / OSINT Google** — identificacao do worm via dominio .ru (Infection3)
- **SSH + SCP** — acesso ao servidor Kali

---

## Analise Detalhada

- Infection1 (Emotet): ver secao abaixo
- Infection2 (Redline Stealer): ver [infection2.md](infection2.md)
- Infection3 (Phorphiex): ver [infection3.md](infection3.md)

---

# Infection1.pcap — Detalhamento

**Vitima:** `192.168.75.249` | **Malware:** Emotet | **PCAP:** `Infection1.pcap`

---

## Metodologia — Infection1

Consultas ZQL principais no Brim:
```zql
http | count() by id.orig_h | sort -r count
http | status_code==404 | cut host, status_code | sort -u
http | response_body_len==1309 | cut host, id.resp_h
dns | query=="cab.myfkn.com" OR query=="CAB.MYFKN.COM" | count()
http | host=="bhaktivrind.com" | cut uri
http | uri endswith ".exe" | cut id.resp_h, uri
```

---

## Flag 1 — IP da Vitima
```
192.168.75.249
```
Identificada como o host com maior volume de requisicoes HTTP de saida na rede `192.168.75.0/24`.

## Flag 2 — Dominios com HTTP 404
```
cambiasuhistoria.growlab.es,www.letscompareonline.com
```
Sites WordPress comprometidos usados como infraestrutura C2 do Emotet. Retornaram 404 indicando que o endpoint ja havia sido removido no momento da captura.

## Flag 3 — Dominio + IP com response_body_len 1309
```
ww25.gocphongthe.com,199.59.242.153
```
Conexao HTTP 200 OK com 1.309 bytes nao comprimidos. Dominio vietnamita comprometido usado como dropper/stager.

## Flag 4 — DNS Unicas para cab.myfkn.com
```
7
```
Beaconing DNS com 7 requisicoes unicas (incluindo variante em maiusculas `CAB.MYFKN.COM`). TTL curto tipico do Emotet.

## Flag 5 — URI do bhaktivrind.com
```
/cgi-bin/JBbb8/
```
Endpoint CGI gerado proceduralmente — padrao caracteristico do Emotet para check-in com C2.

## Flag 6 — Servidor Malicioso + Executavel
```
185.239.243.112,catzx.exe
```
Download via HTTP GET do payload inicial `catzx.exe` apos check-in bem-sucedido com o C2.

## Flag 7 — Nome do Malware (VirusTotal)
```
Emotet
```
Identificado via VirusTotal pelos dominios da Flag 2. Trojan bancario/modular (tambem conhecido como Heodo) altamente prolífico, com infraestrutura baseada em sites WordPress comprometidos.

---

## IOCs — Infection1

| Tipo | Valor |
|------|-------|
| IP Vitima | `192.168.75.249` |
| C2 (404) | `cambiasuhistoria.growlab.es` |
| C2 (404) | `www.letscompareonline.com` |
| Dropper dominio | `ww25.gocphongthe.com` |
| Dropper IP | `199.59.242.153` |
| C2 DNS beaconing | `cab.myfkn.com` |
| C2 HTTP check-in | `bhaktivrind.com` |
| Servidor malicioso | `185.239.243.112` |
| Payload | `catzx.exe` |
| Familia | **Emotet** |

---

## Fluxo de Infeccao — Infection1

1. Tentativa de contato com C2s (`cambiasuhistoria.growlab.es` e `www.letscompareonline.com`) — ambos retornaram 404
2. Conexao bem-sucedida ao dropper `ww25.gocphongthe.com` (199.59.242.153) com 1.309 bytes
3. Beaconing DNS para `cab.myfkn.com` — 7 requisicoes unicas
4. Check-in HTTP com `bhaktivrind.com` via `/cgi-bin/JBbb8/`
5. Download do payload `catzx.exe` de `185.239.243.112`

---

## Licoes Aprendidas

1. **Emotet usa sites WordPress comprometidos como C2** — dominios aparentemente legitimos podem ser infraestrutura maliciosa
2. **C2s com 404 indicam infraestrutura parcialmente derrubada** — mesmo assim revelam IOCs valiosos
3. **Beaconing DNS com TTL curto e marca registrada do Emotet** — buscar dominios com muitas queries repetidas
4. **URIs CGI geradas proceduralmente** — paths como `/cgi-bin/XXXXX/` sao tipicos de Emotet
5. **VirusTotal e essencial para identificacao via dominios** — pesquisar os dominios C2 direto na plataforma
