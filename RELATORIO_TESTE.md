# Relatório de teste antes da entrega

## Execução final

- Fonte: https://www.tvonlinehd.com.br/
- Coleta UTC: 2026-12-08T01:04:33.888679+00:00
- Término dos testes UTC: 2026-12-08T01:06:46.947401+00:00
- Catálogo: **603 canais únicos**, 636 opções disponíveis.
- Canais testados: **603**; todos os canais encontrados foram avaliados.
- Tentativas registradas: **609**. Opção alternativa usada quando a primeira não confirma vídeo; URLs idênticas compartilham teste.
- Vídeo decodificado: **509**; vídeo e áudio decodificados: **508**.
- Inconclusivos: **43**; falha conclusiva nesta rodada: **51**.
- Mantidos na lista principal: **603**; removidos nesta rodada: **0**.
- Lista confirmada: **509 entradas**.
- Concorrência: 24 processos no máximo; alvo 4 segundos de conteúdo; timeout 30 segundos por tentativa.
- Software: ffmpeg version 4.4.2-0ubuntu0.22.04.1 Copyright (c) 2000-2021 the FFmpeg developers.

Houve uma varredura inicial de todo o catálogo, com 515 canais confirmados com vídeo e 514 com áudio. Depois de refinar a classificação de erros de rede e adicionar seu teste automatizado, foi executada **uma segunda varredura completa com o código final**, cujos números constam acima. Os resultados diferiram entre as rodadas, demonstrando a volatilidade dos sinais. O estado entregue foi iniciado apenas com a execução final; falhas não foram somadas artificialmente entre esses testes independentes.

## Categorias exatamente como no site

| Categoria | Coletados | Vídeo confirmado | Inconclusivos | Falha conclusiva |
|---|---:|---:|---:|---:|
| Esportes | 19 | 18 | 1 | 0 |
| Infantil | 21 | 14 | 1 | 6 |
| Documentários | 5 | 5 | 0 | 0 |
| Filmes e Séries | 37 | 31 | 5 | 1 |
| Noticias | 34 | 31 | 3 | 0 |
| Abertos | 422 | 356 | 30 | 36 |
| Gospel | 61 | 51 | 2 | 8 |
| Culinária | 4 | 3 | 1 | 0 |

“Todos” é o filtro geral de 603 canais, não uma categoria duplicada na M3U. Nenhum canal atual tem mais de uma categoria específica; o código suporta categorias múltiplas sem perder nomes.

## Completude verificada

O navegador Chromium abriu a página, encontrou 603 cards, clicou em todas as 9 seleções (8 categorias e “Todos”) e comparou **todos os IDs** de cada categoria com o catálogo extraído. Todos coincidiram. O catálogo atual é integral no JavaScript público: não havia links de próxima página nem botões de continuação visíveis. Portanto, não houve truncamento na primeira página. O registro auditável está em `auditoria_coleta.json`.

Caso a fonte mude sua estrutura, o projeto interrompe a execução quando identifica divergência, em vez de afirmar coleta completa sem comprovação. Uma estrutura nova pode exigir adaptação do coletor.

## Critério de reprodução

FFmpeg decodifica a primeira faixa de vídeo e a primeira de áudio, quando presentes. Não se trata de teste HTTP 200, leitura isolada do manifesto ou cópia de pacotes. Vídeo confirmado exige pelo menos 3 frames; áudio confirmado exige bytes de áudio decodificado na saída. A duração alvo é 4 segundos, com limite total por tentativa.

TV Modelo confirmou vídeo sem decodificação de áudio na amostra; está identificada no JSON. Os demais sinais sem vídeo são classificados conforme erro: timeouts, DNS, TLS, HTTP 401/403/429/451 e 5xx ficam inconclusivos. Falhas conclusivas de reprodução, como 404 ou ausência de vídeo na amostra sem erro de rede identificado, recebem um incremento de falha. Isso não é prova de encerramento definitivo de um canal.

## Testes automatizados

**10 testes aprovados**, com evidência em `testes_automatizados.txt`:

1. Ativo zera contador.
2. Ausente do catálogo, mas ativo, é mantido.
3. Ausente e inativo é removido após 6 falhas.
4. Parsing integral do catálogo e validação de URLs.
5. Catálogo vazio ou HTML sem estrutura é rejeitado.
6. Classificação de rede, TLS, HTTP, timeout e vídeo.
7. Inconclusivos e apagão não aumentam contadores.
8. Múltiplas categorias são preservadas.
9. Novos canais são adicionados, sem falsificar a lista confirmada.
10. Simulação de 8 falhas: permanece nas primeiras 5, sai na sexta, não volta por simples redescoberta e retorna quando confirma vídeo.

O YAML do workflow, o cron de 6 horas, as permissões de escrita, a sintaxe Python e a sintaxe dos comandos shell foram verificados. As duas M3U foram reabertas e seus IDs, nomes, categorias e URLs foram confrontados com o estado e com os testes finais.

## Limitações e itens não executados

- Nenhum teste em TV física/SS IPTV foi executado neste servidor Linux.
- Não foi executada instalação no Windows; o arquivo `.bat` e as instruções locais são fornecidos para essa etapa.
- O workflow foi verificado estruturalmente, mas não foi disparado em uma conta GitHub: a implantação e permissões dependem do usuário.
- Decodificação de áudio não comprova som audível, e um trecho curto não comprova estabilidade por horas.
- Cabeçalhos aceitos pelo VLC/FFmpeg podem ser ignorados pelo SS IPTV; codecs, HTTPS e localização também podem variar na TV.
- Não há contorno de DRM, login, CAPTCHA ou restrição de acesso, nem proxy/transcodificação incluídos.
- Logotipos e EPG não foram testados; os logotipos são os fornecidos no catálogo e não há EPG acrescentado.
