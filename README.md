# DayZ & Deadside Helper

Multi-tool para **DayZ** e **Deadside** com interface gráfica e HUD sobre o jogo.

## ⬇️ Download

Baixe o executável pronto na aba **[Releases](../../releases)** — é só baixar o `DayZ_Deadside_Helper.exe` e abrir. Não precisa instalar nada.

## 📸 Screenshots

### HUD sobre o jogo
![HUD do Helper sobre o Deadside](docs/screenshots/hud.png)

### Tela principal
![Tela principal do Helper](docs/screenshots/tela-principal.png)

### Configurações Gerais
![Configurações Gerais do Helper](docs/screenshots/configuracoes.png)

## ✨ Funções

- 🚶 **Auto-Walk** — andar automático
- 🏃 **Auto-Sprint** — correr automático
- ⛏️ **Auto-Miner** — minerar automático
- 🎣 **Pesca** — pesca automática
- 🌙 **Visão Noturna** — alterna a calibração de cores do Windows entre máximo e padrão
- 🖥️ **HUD** — painel sobre o jogo mostrando o estado de cada função
- ⌨️ **Teclas configuráveis** — todas as funções têm tecla configurável na tela do app (Configurações Gerais), pra quem não tem teclado numérico poder trocar

## 🛡️ O que ele faz — e o que ele NÃO faz

O Helper **não altera nada do jogo**: não modifica arquivos, não lê nem escreve na memória do jogo, não injeta código e não muda valores internos.

Ele age apenas como um **teclado/mouse automatizado**: aperta as teclas e botões que você mesmo apertaria, nos atalhos configurados por você na tela do app.

A **Visão Noturna** também não mexe no jogo: ela só usa o recurso do próprio **Windows** de calibração de cores, alternando o brilho entre o máximo e o padrão do sistema.

> Mesmo assim, automação de teclas pode ser contra as regras de alguns servidores. Use por sua conta e risco e confira as regras do servidor onde você joga.

## 🔄 Atualização automática

O programa confere a última versão aqui no GitHub ao abrir. Se tiver versão nova, ele avisa e atualiza sozinho — você sempre joga com a versão mais recente sem precisar baixar de novo.

## 🛠️ Para desenvolvedores

O código é aberto: pode baixar, estudar e modificar.

- `autowalk_gui.py` — código principal (Python + Tkinter)
- `DayZ_Deadside_Helper.spec` — configuração do PyInstaller pra compilar o `.exe`

Para compilar:

```bash
pip install pyinstaller pillow numpy
pyinstaller DayZ_Deadside_Helper.spec
```

## ⚠️ Aviso

Use por sua conta e risco. Ferramentas de automação podem violar os termos de alguns servidores/jogos.

