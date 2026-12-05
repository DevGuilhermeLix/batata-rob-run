# 🥔 Batata Rob Run

Gráfico batata para o Rob Run (texturas lisas) pelo perfil do driver **NVIDIA**.

**Não mexe em nenhum arquivo do jogo**: nem na pasta do jogo, nem nas opções salvas. Só muda o perfil do Rob Run no driver, sem afetar outros jogos.

## ⬇️ Baixar
Vá em **[Releases](../../releases/latest)**, baixe o `BatataRobRun.exe` e abra. Não precisa instalar nada.

> O Windows pode mostrar "O Windows protegeu o computador" porque o app não tem assinatura digital. Clique em **Mais informações → Executar assim mesmo**.

## O que muda
Muda o perfil "ROB RUN" do driver, do mesmo jeito que o NVIDIA Profile Inspector.

| Nível | LOD Bias (DX) | Filtro de textura |
|---|---|---|
| Leve | +3 | High performance |
| Médio | +7 | High performance |
| Full | +15 | High performance |

Também desliga "Driver Controlled LOD Bias".
**Desligado** remove essas configurações do perfil.
Na primeira ativação, uma cópia de todos os perfis do driver é salva em `%APPDATA%\BatataRobRun\backup-original.nvdrs`.

## Placa AMD
O driver AMD não tem esse ajuste de textura por jogo, então o app só funciona em NVIDIA.
Na AMD (ex.: RX 580), dá para abrir o AMD Software (Adrenalin) → **Jogos → Rob Run** e colocar **Qualidade da filtragem de textura = Desempenho**. Mudando dentro do perfil do Rob Run (e não em Gráficos → Global), vale só para esse jogo.

## Arquivos
- `app.py`: janela
- `potato.py`: modo driver NVIDIA (`python potato.py full`)
- `nvapi_drs.py`: acesso ao driver NVIDIA (nvapi64.dll)

## Gerar o .exe
```
python -m PyInstaller --noconfirm --onefile --windowed --name BatataRobRun app.py
```

## Atualizar uma versão nova (para quem mantém o projeto)
1. Mude `VERSION` em `app.py`.
2. Rode `.\build.ps1`.
3. Publique: `gh release create vX.Y.Z dist\BatataRobRun.exe --title "vX.Y.Z" --notes "o que mudou"`
