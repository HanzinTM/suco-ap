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
- A duração do toque, em milissegundos (de 0 a 200). O padrão é 40, e o recomendado no Mu fica entre 30 e 50. Zero solta a tecla na hora e o jogo costuma ignorar.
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

## Se não ligar dentro do Mu

Alguns clientes leem o teclado pelo DirectInput e o anti-cheat (GameGuard ou proteção própria do servidor) engole o gancho global. Por isso o atalho padrão não depende só desse gancho: o Suco AP também consulta `GetAsyncKeyState` cerca de 12 vezes por segundo. A tecla física, e os botões laterais do mouse, continuam visíveis com o jogo na frente. Segurar a tecla não fica ligando e desligando.

Se o F8 não fizer nada com o Mu aberto:

1. Olhe a linha **Atalho** na janela. Se ela não mudar para "Atalho detectado", o jogo está engolindo até a leitura do teclado. Capture um **botão lateral do mouse** como atalho.
2. Se o atalho aparece como detectado e mesmo assim a poção não sai, o problema é o envio. Em **Envio para o Mu**, experimente os quatro modos, um de cada vez, e clique em **Testar**:
   - **SendInput (scan code)** — o padrão. É o que mais clientes de DirectInput enxergam.
   - **SendInput (virtual + scan code)** — manda o código virtual e o scan code juntos.
   - **keybd_event** — o caminho antigo do Windows.
   - **Mensagem na janela (PostMessage)** — manda `WM_KEYDOWN` / `WM_KEYUP` direto para a janela, com scan code e contagem de repetição no `lParam`. Funciona mesmo sem o jogo em foco. Escolha a janela na lista; o padrão procura um título que contenha `MU`.
3. Deixe a **duração do toque** entre 30 e 50 ms. O padrão é 40. Zero é permitido, mas o DirectInput costuma ignorar um toque que sobe na hora.
4. Abra `%APPDATA%\SucoAP\log.txt`. Cada detecção de atalho e cada envio ficam lá. Dá para ver qual das duas partes falhou.

O `SucoAP.exe` pede administrador ao abrir. Os dois programas precisam estar no mesmo nível, senão o Windows não entrega tecla nem leitura de atalho para o jogo elevado.

Se o anti-cheat bloquear todo teclado simulado, nenhum desses modos vai fazer o personagem beber poção. Isso fica fora do que o Suco AP pode fazer: o programa não mexe na memória do jogo e não tenta furar a proteção.

## Testes

Na pasta do projeto, com as dependências de desenvolvimento:

```powershell
python -m pip install -r requirements-dev.txt
python -m pytest
```

Os testes cobrem a configuração, o intervalo de cada tecla, a borda do atalho (inclusive botão lateral do mouse, sem disparar duas vezes), o `lParam` da mensagem para a janela, o log e o formato da estrutura `INPUT` de 40 bytes. Eles não apertam teclas de verdade.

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
- `suco_ap/sender.py` — SendInput, keybd_event e PostMessage
- `suco_ap/hotkeys.py` — atalho global
- `suco_ap/poller.py` — leitura por GetAsyncKeyState
- `suco_ap/log.py` — registro em log.txt
- `suco_ap/theme.py` — cores e o emblema desenhado

## Aviso

Macros podem ser contra as regras do servidor em que você joga. Use se o servidor permitir. O Suco AP só pressiona teclas no seu computador. Ele não mexe na memória do jogo.
