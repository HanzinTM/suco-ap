# Suco AP

Auto poção para Mu Online. Enquanto está **ATIVO**, o Suco AP pressiona Q, W e E no intervalo que você escolher, para usar as poções sozinho. A janela é em português.

O programa é feito para o cliente do Mu Online no Windows. As teclas saem por `SendInput` com o código de varredura do teclado (scan code), que é o que o jogo costuma enxergar. O visual da janela é original: verde-mar, oceano escuro e vermelho.

O ícone da janela e do `SucoAP.exe` é o retrato oficial do campeão Pyke, baixado do Data Dragon da Riot Games. A imagem pertence à Riot Games. Este projeto é um trabalho de fã, sem fins comerciais, e não é endossado pela Riot.

## Download

A versão pronta está nas [Releases](https://github.com/HanzinTM/suco-ap/releases). Baixe o `SucoAP.exe` da release mais recente. Não precisa instalar Python nem gerar o arquivo.

O executável não tem assinatura digital. O Windows SmartScreen ou o antivírus pode avisar que o programa é desconhecido ou perigoso. Isso é comum em executáveis gerados pelo PyInstaller e que ainda não foram assinados. Se você confia neste repositório, no SmartScreen escolha **Mais informações** e depois **Executar assim mesmo**.

## O que dá para configurar

- Ligar ou desligar Q, W e E, cada uma por conta própria.
- O intervalo de cada tecla, em milissegundos (de 5 a 600000).
- A duração do toque, em milissegundos (de 0 a 200). O padrão é 40. Zero solta a tecla na hora. Se o Mu ignorar o aperto, aumente.
- Um atalho global para alternar ligado/desligado, ou um atalho para iniciar e outro para parar.
- Tudo isso volta na próxima abertura.

O estado aparece grande na janela: **ATIVO** ou **INATIVO**.

## Requisitos

Para usar o `SucoAP.exe` baixado na release:

- Windows 10 ou 11, 64 bits
- O Mu Online aberto e com a janela em foco na hora de beber poção

Para rodar a partir do código-fonte, também é preciso Python 3.11 ou mais novo, com a opção "Add python.exe to PATH" marcada no instalador.

## Instalar e rodar

No PowerShell, na pasta do projeto:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m suco_ap
```

No Prompt de Comando, ative com `.venv\Scripts\activate.bat`.

Depois de instalar as dependências, `run.bat` também abre o programa.

## Como usar

1. Abra o Mu Online e deixe a janela do jogo na frente quando for usar as poções.
2. No Suco AP, deixe marcadas as teclas que quer repetir. O padrão é Q, W e E ligadas, com 1000 ms de intervalo.
3. Ajuste o intervalo de cada uma. Ele é o tempo entre um aperto e o próximo daquela tecla.
4. Se o personagem não beber, aumente a "Duração do toque" para algo entre 40 e 80 ms.
5. O atalho padrão é **F8**: aperta uma vez e liga, aperta de novo e desliga. Clique em **Capturar** e aperte outra tecla para trocar. Esc cancela a captura. Q, W e E não servem de atalho, porque são as poções.
6. Se preferir, escolha "Iniciar e parar separados" e capture uma tecla para cada ação.
7. Clique em **Iniciar** ou use o atalho. O painel muda para **ATIVO** e o botão passa a dizer **Parar**.
8. Feche a janela para encerrar. A configuração já foi salva.

O Suco AP não lê a vida do personagem. Ele só repete as teclas no intervalo marcado. As três não descem ao mesmo tempo: na largada elas saem escalonadas, e cada uma segue o próprio intervalo.

## Onde a configuração fica

No Windows:

```text
%APPDATA%\SucoAP\config.json
```

Para usar outro arquivo, defina a variável `SUCO_AP_CONFIG` com o caminho completo.

## Por que SendInput com scan code

O Mu Online lê o teclado pelo DirectInput. Mandar só a tecla virtual, ou uma mensagem `WM_KEYDOWN` para a janela, muitas vezes não faz o personagem beber a poção.

Cada aperto chama `SendInput` assim:

- `type` = `INPUT_KEYBOARD`
- `wVk` = 0
- `wScan` = código de varredura da tecla (conjunto 1)
- para descer: `dwFlags` = `KEYEVENTF_SCANCODE`
- para soltar: `dwFlags` = `KEYEVENTF_SCANCODE | KEYEVENTF_KEYUP`

O scan code vem de `MapVirtualKeyW`, então acompanha o layout do Windows. Se essa chamada não devolver nada, o programa usa a tabela de Q, W e E (`0x10`, `0x11`, `0x12`). Essas posições são as mesmas no teclado ABNT2 e no QWERTY americano.

É o mesmo caminho da biblioteca `pydirectinput`. O código está em `suco_ap/sender.py` em vez de depender dela, para o tempo entre descer e soltar a tecla ficar explícito. O Mu costuma ignorar um toque que sobe rápido demais.

O atalho global usa o `pynput`, que no Windows instala um gancho de teclado de baixo nível. Por isso o F8 funciona com o jogo na frente. A repetição automática do teclado não fica ligando e desligando o programa.

### Administrador

Se o Mu Online foi aberto como administrador, o Windows não entrega tecla simulada nem gancho de teclado para um programa comum. Os dois precisam estar no mesmo nível.

Feche o Suco AP e abra de novo com o botão direito, **Executar como administrador**. O mesmo vale para o `SucoAP.exe`.

O executável deste projeto **não** pede administrador sozinho. Se quiser que ele sempre eleve, troque `uac_admin=False` por `uac_admin=True` em `suco_ap.spec` e gere de novo.

Um cliente com proteção que bloqueia teclado simulado pode ignorar o `SendInput`. O Suco AP não tenta furar esse tipo de proteção.

## Testes

Na pasta do projeto, com as dependências de desenvolvimento:

```powershell
python -m pip install -r requirements-dev.txt
python -m pytest
```

Os testes cobrem a leitura e a gravação do JSON, o intervalo de cada tecla (inclusive não disparar uma rajada quando o relógio atrasa), o escalonamento inicial, o atalho e o formato da estrutura `INPUT` de 40 bytes usada no `SendInput` de 64 bits. Eles não apertam teclas de verdade.

## Gerar o SucoAP.exe

Quem só quer usar o programa pode baixar o arquivo na seção [Download](#download). O passo abaixo é para quem prefere gerar o exe na própria máquina.

No Windows, na pasta do projeto, com o Python no PATH:

```powershell
build.bat
```

O script instala o que está em `requirements.txt` e o PyInstaller, e roda:

```powershell
python -m PyInstaller --noconfirm --clean suco_ap.spec
```

O executável sai em `dist\SucoAP.exe`. É um arquivo só, sem console. Dá para copiar esse `.exe` para outro Windows 64 bits sem instalar Python. A configuração continua em `%APPDATA%\SucoAP\config.json`.

O build precisa ser feito no Windows. O spec recusa rodar em outro sistema.

## Código

- `suco_ap/gui.py` — janela
- `suco_ap/config.py` — configuração em JSON
- `suco_ap/repeater.py` — laço dos intervalos
- `suco_ap/sender.py` — `SendInput` com scan code
- `suco_ap/hotkeys.py` — atalho global
- `suco_ap/theme.py` — cores e o emblema desenhado

## Aviso

Macros podem ser contra as regras do servidor em que você joga. Use se o servidor permitir. O Suco AP só pressiona teclas no seu computador. Ele não mexe na memória do jogo.
