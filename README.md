# 🥔 Batata Rob Run

Gráfico batata para o Rob Run: texturas lisas e mais FPS, com placa **NVIDIA, AMD ou Intel**.

## ⬇️ Baixar
Vá em **[Releases](../../releases/latest)**, baixe o `BatataRobRun.exe` e abra. Não precisa instalar nada.

> O Windows pode mostrar "O Windows protegeu o computador" porque o app não tem assinatura digital. Clique em **Mais informações → Executar assim mesmo**.

## 1. Driver NVIDIA (só placas NVIDIA)
Muda o perfil "ROB RUN" do driver, do mesmo jeito que o NVIDIA Profile Inspector.

| Nível | LOD Bias (DX) | Filtro de textura |
|---|---|---|
| Leve | +3 | High performance |
| Médio | +7 | High performance |
| Full | +15 | High performance |

Também desliga "Driver Controlled LOD Bias".
**Desligado** remove essas configurações do perfil.
Na primeira ativação, uma cópia de todos os perfis do driver é salva em `%APPDATA%\BatataRobRun\backup-original.nvdrs`.

## 2. Config do jogo (qualquer placa: NVIDIA, AMD, Intel)
Muda as opções gráficas que o jogo salva em
`%USERPROFILE%\AppData\LocalLow\Kefir\ROB RUN\settings\settings_steam_*.dat`. É o mesmo que mudar no menu do jogo, mas permite ir além do que o menu oferece.
**O jogo precisa estar fechado**, porque ele regrava esse arquivo quando fecha.

| Nível | O que muda |
|---|---|
| Leve | Texturas na metade |
| Médio | Texturas em 1/4, sem sombras, grama, distância da grama e água no baixo, sem filtro anisotrópico |
| Full | O Médio + texturas em 1/8, sem antialiasing, culling baixo, sem HDR e sem luzes extras |

**Desligado** volta exatamente os valores que estavam antes.
Cópias do arquivo original ficam em `%APPDATA%\BatataRobRun\jogo-original-*.dat`.

Para placa AMD (ex.: RX 580), também ajuda abrir o AMD Software (Adrenalin) e, no perfil do Rob Run, colocar **Qualidade da filtragem de textura = Desempenho**.

## Arquivos
- `app.py`: janela
- `potato.py`: modo driver NVIDIA (`python potato.py full`)
- `game_settings.py`: modo config do jogo (`python game_settings.py full`)
- `nvapi_drs.py`: acesso ao driver NVIDIA (nvapi64.dll)

## Gerar o .exe
```
python -m PyInstaller --noconfirm --onefile --windowed --name BatataRobRun app.py
```

## Atualizar uma versão nova (para quem mantém o projeto)
1. Mude `VERSION` em `app.py`.
2. Rode `.\build.ps1`.
3. Publique: `gh release create vX.Y.Z dist\BatataRobRun.exe --title "vX.Y.Z" --notes "o que mudou"`
