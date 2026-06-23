# ✈️ Roteiro

Planejador de viagens para **qualquer destino**: gera um roteiro pronto com
**lugares para visitar**, **links de busca de voos e hotéis** e um **resumo
financeiro** com câmbio ao vivo — tudo em Markdown.

> **Sem chaves de API e sem dependências.** Só Python 3.10+ (stdlib).

## Fontes de dados

| Dado | Provedor | Como |
|------|----------|------|
| Geocoding + atrações | [OpenStreetMap](https://www.openstreetmap.org) (Nominatim + Overpass) | Dados reais, sem cadastro |
| Voos | Google Flights / Skyscanner / Kayak | Links prontos → preço ao vivo no site |
| Hotéis | Booking.com / Airbnb / Google Hotels | Links prontos com datas e hóspedes |
| Câmbio | [open.er-api.com](https://open.er-api.com) | Cotação ao vivo (fallback offline) |
| Preço de voos/hotéis | heurística por distância/estilo | **Estimativa** — confira o real nos links |

## Uso

```bash
# Modo interativo (perguntas no terminal)
python roteiro.py

# Modo direto
python roteiro.py --from GRU --to Paris --depart 2026-08-01 --nights 5 \
    --budget 40000 --currency BRL --style medio --travelers 2 --out roteiro.md
```

### Argumentos

| Flag | Descrição |
|------|-----------|
| `--from` / `--to` | Origem/destino (cidade ou código IATA, ex.: `GRU`, `Paris`) |
| `--depart` | Data de ida `YYYY-MM-DD` |
| `--return` / `--nights` | Data de volta **ou** número de noites |
| `--travelers` | Nº de viajantes (padrão 1) |
| `--budget` / `--currency` | Orçamento e moeda (`BRL`, `USD`, `EUR`, `GBP`, `CAD`...) |
| `--style` | `economico` \| `medio` \| `luxo` |
| `--interests` | `turismo,natureza,museus,gastronomia,historia` |
| `--lodging-paid` | Passagens/hospedagem já pagas (fora do orçamento) |
| `--out` | Salvar relatório em arquivo `.md` |
| `--no-live` | Não buscar câmbio online (usa fallback) |

## Estrutura

```
planner/
  http.py              # helpers HTTP (urllib) com User-Agent
  currency.py          # conversão de moedas + cotação ao vivo
  models.py            # TripRequest, Plan
  data.py              # parâmetros por estilo/interesse + mapa IATA
  booking.py           # deep-links de voos/hotéis + estimativas heurísticas
  planning.py          # orquestra providers e monta o plano
  report.py            # render Markdown
  cli.py               # CLI + modo interativo
  prompts.py           # entrada validada no terminal
  providers/
    geo.py             # geocoding via Nominatim (OSM)
    attractions.py     # atrações via Overpass (OSM)
roteiro.py             # ponto de entrada
```

## Limitações

- Preços de voos/hotéis são **estimativas** (não há API pública gratuita de
  preços ao vivo sem cadastro). Use os links para o valor real.
- O ranking de atrações usa sinais de notoriedade do OSM (wikidata, wikipedia,
  imagem...) — bom, mas não é um índice de popularidade real.
- O Overpass público tem limite de taxa; execuções em sequência podem falhar
  temporariamente (cada `roteiro.py` faz só 1 consulta).
