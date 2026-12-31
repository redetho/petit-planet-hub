# Petit Planet Hub v1.0.0

**PT-BR** | [English](#english)

Overlay leve, gratuito e open-source para **Petit Planet** (Windows 10/11), sem anúncios e sem ler nem injetar memória do jogo.

### Baixar e instalar (1 clique)
- **[PetitPlanetHub-Instalador.exe](https://github.com/redetho/petit-planet-hub/releases/latest/download/PetitPlanetHub-Instalador.exe)** — instalador automático bilíngue (detecta PT-BR ou English do Windows, instala sem admin em `%LOCALAPPDATA%\PetitPlanetHub`).
- **[Versão Portátil (.zip)](https://github.com/redetho/petit-planet-hub/releases/latest)** — execute direto sem instalação.

### Recursos principais
- **Agora:** lista em tempo real do que spawna no horário/estação atual, separando **Ilhas principais (189)** e **Ilhotas · Timelock (128)**, filtros de raridade, `Só noite` / `Só dia`, `Faltam` e `Caçando agora` (até 6 alvos fixados).
- **Omnifólio:** todos os **317 animais** nos **27 álbuns oficiais** (Peixes, Insetos, Costeiras) na ordem exata do jogo, além de Flores e Plantações + Guia **Dreamcrown**.
- **Vizinhos (Automático):** ao conversar no jogo, abre o card com **Favoritos**, **Tags que gosta** e **O que evitar** (`392×304` sem corte). Fecha sozinho ao encerrar o diálogo, ignora vizinhos já presenteados hoje e fecha após ~550 ms ao marcar entregue. NPCs sem amizade (`Mobai`, `Elsasani`, `Trixie`, `Glenn`) ficam recolhidos no rodapé.
- **Diárias & Receitas:** checklist com **reset global automático às 11:00 UTC** (= `08:00` no Brasil, convertido para o seu fuso), timers de colheita com `Repetir`, modal **Receitas & Lucro** e calculadora de Madeira.
- **PT-BR & English completos:** detecta o idioma do sistema automaticamente ou permite trocar nos Ajustes e no Tour de 3 passos da 1ª abertura.
- **Visual leve & aconchegante:** modo Claro e **Noite Estrelada**, partículas sazonais GPU-only (pausadas quando oculto ou em Modo Pílula), celebrações festivas ao bater 100% e sons suaves opcionais.

### Atalhos
| Atalho | Ação |
| --- | --- |
| `Ctrl+T` | Alternar entre painel completo e **Modo Pílula** |
| `Ctrl+Shift+V` | Detectar vizinho na tela manualmente |
| `Ctrl+K` | Buscar na aba ativa |
| `1`–`4` | Trocar de aba |
| `←` / `→` / `P` / `Espaço` / `Esc` | Navegar detalhes, fixar alvo, marcar e voltar |

### Privacidade & Atualizações
- Zero leitura de memória, zero injeção, zero telemetria.
- O watcher só reage a `PetitPlanet.exe` (esconde sozinho no Alt+Tab).
- Atualizações seguras em **Ajustes → Verificar → Atualizar** com verificação SHA-256 e backup automático, **nunca sobrescrevendo** `data/user_state.json`.

---

## English

Lightweight, free, open-source desktop companion overlay for **Petit Planet** (Windows 10/11) — zero ads, zero game memory reading or injection.

### Download & Install (1 click)
- **[PetitPlanetHub-Instalador.exe](https://github.com/redetho/petit-planet-hub/releases/latest/download/PetitPlanetHub-Instalador.exe)** — bilingual installer (auto-detects Portuguese or English from Windows, installs without admin rights to `%LOCALAPPDATA%\PetitPlanetHub`).
- **[Portable version (.zip)](https://github.com/redetho/petit-planet-hub/releases/latest)** — extract and run without installing.

### Key Features
- **Now:** real-time list of active spawns split by **Main islands (189)** vs **Islets · Timelock (128)**, rarity filters, `Night only` / `Day only`, `Missing`, and `Hunting now` (pin up to 6 targets).
- **Omnidex:** all **317 creatures** across the **27 official albums** (Fish, Insects, Shore) in exact in-game order, plus Flowers, Crops, and the **Dreamcrown** mutation guide.
- **Neighbors (Automatic):** automatically displays **Favorites**, **Liked tags**, and **Avoid** when chatting in-game (`392×304`, zero clipping). Auto-dismisses when dialogue ends, skips already-gifted neighbors, and closes ~550 ms after marking gifted. Service NPCs stay folded at the bottom.
- **Dailies & Recipes:** daily checklist anchored at **11:00 UTC** (automatically converted to your local timezone), harvest timers with `Repeat`, **Recipes & Profit** modal, and Wood calculator.
- **Full PT-BR & English:** auto-detects OS language, plus a switcher in Settings and the 3-step first-run tour.
- **Cozy & lightweight:** Light and **Starry Night** themes, GPU-only seasonal ambient particles (paused when hidden or in Pill mode), festive bursts on 100% completion, and optional soft Web Audio chimes.

### Hotkeys
| Shortcut | Action |
| --- | --- |
| `Ctrl+T` | Toggle full panel / **Ghost Pill** |
| `Ctrl+Shift+V` | Manually detect neighbor on screen |
| `Ctrl+K` | Focus active tab search |
| `1`–`4` | Switch tabs |
| `←` / `→` / `P` / `Space` / `Esc` | Step details, pin target, mark caught/gifted, close |

### Privacy & Updates
- No memory reading, no DLL injection, no telemetry.
- Only responds to `PetitPlanet.exe` (auto-hides on Alt+Tab).
- Safe incremental updates via **Settings → Check → Update** with SHA-256 verification and automatic backups, **never overwriting** `data/user_state.json`.
