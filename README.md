# Petit Planet Hub v0.6.4

Overlay leve e gratuito em **PT-BR** para **Petit Planet** (Windows 10/11). Sem anúncios, sem Overwolf e sem ler a memória do jogo.

## Instalar em 1 clique (recomendado)

**[Baixar PetitPlanetHub-Instalador.exe](https://github.com/redetho/petit-planet-hub/releases/latest/download/PetitPlanetHub-Instalador.exe)**

1. Baixe e abra o `PetitPlanetHub-Instalador.exe`.
2. Se aparecer o aviso azul do Windows (**SmartScreen**), clique em **Mais informações → Executar assim mesmo**. Isso acontece em apps indie de código aberto sem certificado pago.
3. Clique em **Instalar agora** e pronto! O instalador cria atalho na Área de Trabalho e configura para abrir junto com o jogo (opcional, sem precisar de admin).

> **Prefere a versão portátil?** Baixe o `.zip` na página de [Releases](https://github.com/redetho/petit-planet-hub/releases/latest), extraia em uma pasta e abra `Iniciar_PetitPlanet_Hub.bat` (requer Python 3.10+ com `pywebview` e `pillow`).

## O que o app faz
- **Agora**: mostra peixes, insetos e criaturas costeiras disponíveis no horário e estação atual, com filtros **`Faltam`**, **`Só noite`/`Só dia`**, ordenação (**`Preço ↓` / `Raridade ↓` / `A–Z`**) e faixa **`Caçando agora`** (até 6 alvos).
- **Omnifólio**: 317 criaturas separadas nas mesmas abas e álbuns do jogo, com raridade (Cinza / Roxo / Dourado), foto real, local, clima e progresso por categoria.
- **Vizinhos (Auto)**: detecta quando você conversa com um vizinho e mostra presentes favoritos e itens a evitar na hora (ou aperte **`Ctrl+Shift+V`**).
- **Receitas & Lucro**: clique em qualquer prato nos presentes dos vizinhos (ou em **Receitas** na aba Diárias) para ver ingredientes, buffs e a calculadora rápida de Madeira.
- **Diárias (Reset 08:00)**: checklist personalizável, timers nomeados com botão **Repetir** e aviso sonoro suave.
- **Ghost Pill (`Ctrl+T`)**: recolhe para uma pílula discreta (`212×42`) mostrando o timer ou quantos alvos você está caçando — e se esconde sozinho no Alt+Tab.
- **Tema opcional "Noite Estrelada"**: ative em **Ajustes (⚙)** se preferir modo escuro.

## Atalhos rápidos
| Atalho | Ação |
| --- | --- |
| `Ctrl+T` | Alternar entre app completo e pílula |
| `Ctrl+Shift+V` | Detectar vizinho na tela agora |
| `Ctrl+K` | Focar busca da aba atual |
| `1` – `4` | Trocar de aba |
| `←` / `→` | Folhear itens na tela de detalhe |
| `P` | Fixar/desafixar alvo em `Caçando agora` |
| `Espaço` | Marcar como pego / presente dado |
| `Esc` | Voltar / fechar janela |

## Atualizações automáticas
Quando sair versão nova com mais peixes, vizinhos ou melhorias:
1. Clique em **Ajustes (⚙) → Atualização Remota → Verificar**.
2. Clique em **Atualizar**.
Seu progresso salvo (`data/user_state.json`) nunca é sobrescrito.

## Privacidade & Segurança
- Código 100% aberto aqui no GitHub.
- Zero leitura/injeção de memória do jogo (usa apenas título da janela e OCR local do Windows quando você fala com um vizinho).
- Seu progresso fica salvo somente no seu PC em `%LOCALAPPDATA%\PetitPlanetHub\data\user_state.json`.
- Para desinstalar, abra o atalho **Desinstalar Petit Planet Hub** no Menu Iniciar ou rode o instalador novamente e clique em **Desinstalar**.
