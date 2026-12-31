# Como compartilhar e atualizar o Petit Planet Hub (GitHub)

Repositório oficial: `https://github.com/redetho/petit-planet-hub`

## Link para mandar pros amigos
- **Instalador 1 clique:** `https://github.com/redetho/petit-planet-hub/releases/latest/download/PetitPlanetHub-Instalador.exe`
- **Página do projeto:** `https://github.com/redetho/petit-planet-hub`

O instalador já deixa configurada a URL do `manifest.json`:
```
https://raw.githubusercontent.com/redetho/petit-planet-hub/main/manifest.json
```
Quando seus amigos clicarem em **Ajustes (⚙) → Verificar → Atualizar**, o app baixa só os arquivos modificados com verificação SHA-256 e backup automático em `.update_backup/` — **sem nunca sobrescrever** `data/user_state.json`.

## Como lançar uma atualização nova (3 comandos)
```powershell
python updater.py --build-manifest --app-version 0.6.5 --data-version 2026.12.30.13
git add . && git commit -m "v0.6.5: ..." && git push
```
*(Se alterar o instalador ou quiser um novo download na página de Releases:)*
```powershell
powershell -ExecutionPolicy Bypass -File installer\build_installer.ps1
gh release create v0.6.5 dist\PetitPlanetHub-Instalador.exe dist\PetitPlanetHub-v0.6.5-Portatil.zip --title "Petit Planet Hub v0.6.5"
```
