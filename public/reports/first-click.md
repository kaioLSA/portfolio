# First Click — Writeup

**Plataforma:** FIAP CTF  
**Categoria:** Forense Digital / Browser Forensics  
**Pontos:** 100  
**Flag:** `FIAP{https://massgrave.dev/evaluation_editions}`

---

## Descrição do Desafio

> Durante uma investigação forense em uma estação Windows 10, foi solicitado identificar qual foi o primeiro site acessado pelo usuário após o sistema ser utilizado. O artefato (Windows10.raw) foi coletado para análise. Evidências indicam que a navegação inicial ocorreu através do navegador Microsoft Edge.
>
> Descubra qual foi a URL do primeiro site acessado pelo usuário.

**Formato:** `FIAP{url}`

Arquivo fornecido: `Windows10.raw` (51MB — imagem de disco NTFS)

---

## Análise

### 1. Identificação do artefato

```bash
file Windows10.raw
# → DOS/MBR boot sector MS-MBR Windows 7, disk signature 0x261e2308

mmls Windows10.raw
# → Partição NTFS: setor 128 a 98431 (98304 setores)
```

### 2. Montagem da partição NTFS

```bash
sudo mount -t ntfs-3g -o ro,loop,offset=$((128*512)) Windows10.raw /mnt/win10
```

**Estrutura relevante encontrada:**
```
/mnt/win10/Users/Uroushsky/
├── AppData/
│   ├── Roaming/Microsoft/Windows/Recent/
│   │   ├── AutomaticDestinations/    ← Jump Lists (histórico de apps)
│   │   └── CustomDestinations/
└── attack/
```

### 3. Identificação do Jump List do Microsoft Edge

Os arquivos `AutomaticDestinations` armazenam o histórico de acesso recente (MRU) por aplicativo. Cada arquivo é nomeado com o **AppID** do aplicativo:

| AppID | Aplicativo |
|-------|-----------|
| `9d1f905ce5044aee` | **Microsoft Edge (EdgeHTML)** |
| `5f7b5f1e01b83767` | Outro |

```bash
fls -r -o 128 Windows10.raw | grep automaticDestinations
# → r/r 84-128-1: 9d1f905ce5044aee.automaticDestinations-ms  ← Edge!
```

### 4. Extração e análise do Jump List do Edge

```bash
icat -o 128 Windows10.raw 84 > edge_jumplist.dat
file edge_jumplist.dat
# → Composite Document File V2 (OLE/Structured Storage)
```

O arquivo OLE contém:
- **Stream `1`** (341 bytes) — LNK do primeiro site acessado
- **Stream `2`** (575 bytes) — LNK do segundo site acessado  
- **Stream `DestList`** (698 bytes) — Metadados MRU com timestamps

### 5. Extração das URLs

```python
import olefile, re

ole = olefile.OleFileIO('edge_jumplist.dat')

# Stream 1 → PRIMEIRO acesso (número de stream menor = adicionado primeiro)
s1 = ole.openstream('1').read()
# URL encontrada: https://massgrave.dev/evaluation_editions

# Stream 2 → SEGUNDO acesso
s2 = ole.openstream('2').read()
# URL encontrada: https://www.bing.com/search?q=how%20to%20find%20my%20windows%20product%20key...
```

### 6. Determinação da ordem de acesso

**Método 1 — Numeração dos streams OLE:**
- Stream com número **menor** foi adicionado **primeiro** ao Jump List
- Stream 1 = `massgrave.dev` → PRIMEIRO
- Stream 2 = `Bing` → SEGUNDO

**Método 2 — DestList (ordem MRU):**
O DestList armazena entradas em ordem MRU (mais recente primeiro):
```
DestList entry 1 (posição 0): Bing → MAIS RECENTE (último acesso)
DestList entry 2 (posição 1): massgrave → MAIS ANTIGO (primeiro acesso)
```

**Método 3 — Timestamps FILETIME:**
| URL | FILETIME | Data |
|-----|----------|------|
| Bing (stream 2) | `786e7b4069b5db01` | 2025-04-24 22:35 UTC |
| massgrave (stream 1) | `99c383ca6506db01` | 2024-09-14 05:20 UTC |

massgrave.dev tem o timestamp mais antigo → foi acessado **primeiro**.

Todos os 3 métodos convergem para o mesmo resultado.

---

## Contexto Forense

O usuário `Uroushsky` na máquina `windev2004eval`:
1. Primeiro acessou `https://massgrave.dev/evaluation_editions` — site de ativação/bypass do Windows (KMS Tools)
2. Depois pesquisou no Bing por sua chave de produto do Windows

O arquivo Jump List do Edge armazena o caminho com o esquema `microsoft-edge:https://...`, que é como o Edge registra URLs em atalhos.

---

## Resultado

**Primeira URL acessada:** `https://massgrave.dev/evaluation_editions`

---

## Flag

```
FIAP{https://massgrave.dev/evaluation_editions}
```

---

## Ferramentas Utilizadas

| Ferramenta | Uso |
|------------|-----|
| `mmls` | Leitura da tabela de partições |
| `ntfs-3g` | Montagem do sistema de arquivos NTFS |
| `fls` / `icat` | Listagem e extração de arquivos por inode |
| `olefile` (Python) | Parsing de arquivos OLE/Structured Storage |
| `python3` | Parsing dos streams OLE e timestamps FILETIME |

---

## Timeline da Análise

1. Identificação: `Windows10.raw` = imagem de disco com partição NTFS
2. Montagem com `ntfs-3g` offset setor 128
3. Localização dos Jump Lists em `AutomaticDestinations/`
4. Identificação do AppID `9d1f905ce5044aee` = Microsoft Edge (inode 84)
5. Extração e parsing do OLE: 2 streams (2 URLs) + DestList
6. Determinação da ordem por stream number, posição no DestList e timestamps FILETIME
7. Primeira URL: **`https://massgrave.dev/evaluation_editions`**
