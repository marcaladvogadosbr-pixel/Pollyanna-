# Sistema de acompanhamento processual com jurimetria

Painel de prazos, publicações, processos e jurimetria, alimentado pelos e-mails do
Aviso Urgente (publicações/intimações do DJEN) e dos alertas do Jusbrasil.

- `painel/index.html` — página do painel (abas Prazos, Publicações, Processos, Jusbrasil e Jurimetria).
- `painel/dados.json` — **não versionado** (contém dados de clientes); fica apenas no artefato publicado.
- `scripts/atualizar_dados.py` — mescla os itens novos extraídos dos e-mails, deduplica,
  recalcula vencimentos em dias úteis e reconstrói processos e histograma semanal.

## Rotina diária (tarefa agendada)

1. Ler o `dados.json` atual do artefato.
2. Buscar no Gmail, desde a data `hoje` do arquivo: envios de publicações do Control JUS
   (PDF anexo), e-mails de "Novos andamentos" do Control JUS e alertas do Jusbrasil.
3. Extrair para `novos.json` (`{"pubs": [...], "jus": [...], "andamentos": [...]}`).
4. `python3 scripts/atualizar_dados.py atual.json novos.json dados.json`
5. Republicar somente `dados.json` no artefato.

O script só calcula `vence`/`vence_sug` onde ainda não há data; datas já fixadas
são mantidas e eventuais divergências apenas relatadas (`--recalcular` força o recálculo).

## Regras de contagem dos prazos

Publicação = 1º dia útil após a disponibilização no DJEN (art. 224, §2º, CPC; art. 4º, §3º,
Lei 11.419/2006); início = 1º dia útil seguinte (art. 224, §3º, CPC; art. 775 CLT).
Exclui sábados, domingos, feriados nacionais (inclusive 02/11 e 20/11), Carnaval, Sexta-feira
da Paixão e Corpus Christi; para TRT/TRF/TST também os dias do art. 62 da Lei 5.010/1966
(quarta e quinta da Semana Santa, 11/08, 01/11 e 08/12). Suspensão de 20/12 a 20/01
(art. 775-A CLT; art. 220 CPC). Prazo em dobro e feriados locais/portarias não entram:
conferir sempre no PJe.
