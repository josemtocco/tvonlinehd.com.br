# TV Online HD → M3U para SS IPTV

Projeto Python assíncrono com auditoria em navegador, testes reais de decodificação por FFmpeg, estado persistente e GitHub Actions a cada 6 horas.

## Resultado entregue

Teste realizado em **08/12/2026 (UTC)**, com o catálogo real de https://www.tvonlinehd.com.br/:

- **603 canais** encontrados, com nomes e categorias do site.
- **636 opções de sinal** no catálogo; usa a opção alternativa quando a primeira não decodifica vídeo.
- **509 canais com vídeo confirmado**, sendo **508 com vídeo e áudio decodificados**.
- **43 inconclusivos**, por exemplo timeout/rede/bloqueio.
- **51 falhas conclusivas** nesta rodada.
- **603 entradas na lista principal**, pois ainda não atingiram 6 falhas conclusivas.
- **509 entradas na lista confirmada**; uma delas, TV Modelo, teve vídeo confirmado, mas não áudio.
- Todas as 9 seleções de categoria, incluindo “Todos”, verificadas no Chromium; IDs dos cards idênticos aos do catálogo. Não havia “carregar mais” nem outras páginas no catálogo atual.
- 10 testes automatizados aprovados, incluindo simulação de 8 rodadas de falha e reativação.

Houve duas varreduras completas independentes durante a preparação; os resultados acima são os da última execução, feita com o código final. Na primeira, 515 sinais tiveram vídeo confirmado; na última, 509. Essa variação reforça a necessidade de retenção e atualização periódica. Apenas a última rodada independente foi usada para iniciar o estado entregue.

Esses números são uma fotografia do teste, não uma promessa permanente. Consulte `relatorio.json` após cada atualização. **Decodificar vídeo/áudio neste servidor não garante reprodução na sua TV, nem confirma presença de som audível.** O SS IPTV e cada modelo de TV têm suporte próprio a codecs e cabeçalhos.

## Arquivos

| Arquivo | Uso |
|---|---|
| `tvonlinehd.m3u` | Lista principal, preservando canais enquanto aguardam o limite de falhas. |
| `lista_confirmada.m3u` | Apenas canais com vídeo confirmado na última execução. |
| `gerar_m3u.py` | Coleta, auditoria opcional, teste FFmpeg, atualização de estado e listas. |
| `estado_canais.json` | Histórico, contadores, último link ativo e registros de removidos. **Não apagar.** |
| `fontes_site.json` | Cópia do catálogo público obtido, incluindo opções alternativas. |
| `auditoria_coleta.json` | Páginas percorridas, categorias e confronto com navegador. |
| `relatorio.json` | Resultado individual por canal, tentativas, frames, áudio e erros. |
| `ultima_execucao.txt` | Resumo da execução mais recente. |
| `.github/workflows/atualizar.yml` | Rotina automática e publicação dos resultados no repositório. |
| `tests/test_projeto.py` | Testes da retenção, novas entradas, categorias e coleta inválida. |
| `rodar_no_windows.bat` | Teste local isolado, com saída em `testes_locais`. |
| `RELATORIO_TESTE.md` | Relatório legível do teste antes da entrega. |

## Implantar no GitHub

1. Descompacte o ZIP.
2. Crie um repositório e envie **todo o conteúdo da pasta do projeto**, incluindo a pasta oculta `.github`. Não envie a pasta do projeto como uma subpasta: `gerar_m3u.py` e `requirements.txt` devem estar na raiz.
3. Preserve o `estado_canais.json` entregue. O teste de entrega já é a primeira rodada registrada: os 51 canais com falha conclusiva começam com contador 1.
4. Em **Settings → Actions → General**, permita execução das Actions e, em **Workflow permissions**, habilite **Read and write permissions**, se a organização permitir.
5. Em **Actions → Atualizar M3U TV Online HD → Run workflow**, faça a primeira execução manual. O agendamento só vale para a branch padrão do repositório.
6. Confira o log e o commit de atualização. Os arquivos são publicados na branch padrão, mesmo que ela não se chame `main`.
7. Abra `tvonlinehd.m3u` e escolha **Raw** para obter o endereço da lista. Para um repositório chamado `tvonlinehd`, usuário `SEU_USUARIO` e branch `main`, o formato é:

   `https://raw.githubusercontent.com/SEU_USUARIO/tvonlinehd/main/tvonlinehd.m3u`

   Substitua os dados e a branch pelos seus. Para a lista confirmada, troque o nome do arquivo por `lista_confirmada.m3u`.

**Privacidade:** um repositório público expõe URLs e eventuais tokens temporários do catálogo. Não inclua credenciais pessoais, cookies ou secrets em arquivos. O endereço Raw de um repositório privado não costuma funcionar diretamente no SS IPTV; não coloque tokens do GitHub na TV. Para repositório privado, baixe e carregue a lista localmente ou use uma forma de distribuição de sua responsabilidade. Use somente sinais para os quais você tenha autorização de acesso e respeite as condições das fontes.

### Agendamento

O cron é `17 */6 * * *`: **00:17, 06:17, 12:17 e 18:17 UTC** (21:17 do dia anterior, 03:17, 09:17 e 15:17 em Brasília, UTC−3). GitHub Actions pode atrasar ou deixar de executar uma rodada; não é um relógio de precisão. Em repositórios públicos, workflows agendados podem ser desativados após 60 dias sem atividade no repositório: verifique a página Actions se as atualizações pararem.

As execuções deste workflow não se sobrepõem. Na publicação, os arquivos recém-gerados são preservados, a branch é sincronizada e o push pode ser repetido sem rebase pendente. Se outro processo alterar o estado durante a coleta, a publicação é interrompida para não sobrescrever os contadores: execute novamente. Evite editar estado/listas manualmente durante a execução.

## Carregar no SS IPTV

Na TV, abra **SS IPTV → Configurações → Conteúdo → Playlists externas → Adicionar**, informe o nome e o endereço Raw da lista principal, salve e atualize o conteúdo. A interface pode variar conforme versão/modelo. Use a lista confirmada se preferir visualizar apenas os canais que passaram no teste mais recente.

A lista usa:

- UTF-8, sem BOM, `#EXTM3U` e `#EXTINF:-1` para TV ao vivo.
- `tvg-id`, `tvg-name`, `tvg-logo`, `group-title` e `#EXTGRP`.
- `#EXTSIZE: medium`, com o valor em inglês, sem acento.
- Nomes e categorias preservados, inclusive “Noticias” conforme grafia da fonte.
- URLs diretas, sem iframe, sem páginas de player e sem sufixos `|headers` no link.
- Cabeçalhos de referência/identificação para VLC através de `#EXTVLCOPT`. **O SS IPTV pode ignorá-los**; um sinal que exige esses cabeçalhos pode funcionar no VLC e falhar na TV.

Não se usa `content-type="video"`, pois isso é para VOD: a lista solicitada é de TV ao vivo. Não há EPG fornecido nem conversão/transcodificação de codec neste projeto. Logotipos são os do site; a acessibilidade deles não foi testada individualmente.

## Como coleta todos os canais

A versão atual do site embute `DATA.categories` e `DATA.channels` no JavaScript público da página principal. O navegador transforma esse catálogo inteiro em cards e filtra localmente por categoria. O coletor lê a estrutura integral, não apenas cards visíveis ou o primeiro canal.

O teste de navegador clica em todas as categorias e compara cada conjunto de IDs com os dados coletados. Também esgota eventuais botões visíveis de continuação e verifica o resultado. Links explícitos de próxima página no HTML, dentro do domínio, são percorridos até a fila terminar, sem limite artificial de páginas.

**Limite importante:** este é um adaptador para a estrutura atual do site, não um scraper universal. Se o site trocar `DATA` por uma API diferente ou adicionar paginação dinâmica com novos canais fora do catálogo, a auditoria deve falhar em vez de publicar silenciosamente uma lista incompleta. Será necessário adaptar o coletor. Não há contorno de login, CAPTCHA, DRM ou bloqueio geográfico.

## Retenção, novos canais e proteção contra apagão

- Canal novo: entra na lista principal com todos os metadados do catálogo.
- Canal com vídeo decodificado: contador volta para zero e o melhor link da rodada é guardado.
- Canal com falha conclusiva: contador aumenta em 1 por execução válida, não por URL alternativa.
- Na **sexta falha conclusiva**, o canal sai da lista principal. As primeiras cinco falhas mantêm a entrada.
- Inconclusivo: mantém o canal e o contador anterior; não incrementa e não zera. Assim, o limite pode demorar mais que 36 horas.
- Os removidos permanecem no estado como registros históricos. Não são reinseridos como “novos” a cada coleta; voltam quando um teste confirma vídeo novamente.
- Canal ausente do catálogo: o link anterior também é testado. Se continua ativo, é mantido; se falha conclusivamente, aplica-se o mesmo limite de seis.
- Fonte HTTP bloqueada/indisponível, catálogo vazio, mudança não reconhecida ou queda de mais de 30% no tamanho do catálogo: execução falha sem alterar estado/listas. Isso é proteção intencional, mesmo que uma grande redução possa ser legítima: revise a fonte antes de prosseguir.
- Se menos de 10% dos canais testados confirmarem vídeo, os contadores de falha daquela rodada ficam congelados para evitar exclusão em massa por rede/geo. As listas confirmadas podem diminuir; a principal permanece protegida.

A lista principal prioriza o último link que funcionou. Se a URL nova ainda falhar, conserva a URL anterior em vez de substituir imediatamente por um sinal não confirmado. Não há extensão artificial de validade de links temporários.

## O teste de reprodução

Cada sinal é aberto pelo FFmpeg e **decodificado**, sem `-c copy`. Exige pelo menos 3 frames de vídeo. O teste pede 4 segundos de conteúdo e mapeia a primeira faixa de vídeo e a primeira de áudio, quando existem. Bytes de áudio produzidos confirmam decodificação da faixa, não volume perceptível. Timeout por tentativa: 35 segundos no GitHub; 30 segundos no teste entregue. Uma opção alternativa é testada se a primeira não confirmar vídeo.

As chamadas são assíncronas e os processos de FFmpeg têm concorrência limitada. URLs idênticas são testadas uma vez e o resultado é compartilhado durante a rodada. Isso não altera o número de canais cadastrados. Uma amostra curta não verifica estabilidade por horas, anúncios futuros, todas as faixas de áudio nem decodificação por hardware da TV.

## Executar localmente no Windows sem afetar outros aplicativos

1. Instale Python 3.12 ou superior.
2. Tenha FFmpeg disponível. Para não alterar o PATH global, coloque uma distribuição portátil confiável em `tools\ffmpeg\bin\ffmpeg.exe` dentro do projeto. Se FFmpeg já está no PATH, o script também o encontra.
3. Execute `rodar_no_windows.bat`.

O arquivo cria `.venv` e `.browsers` somente dentro do projeto, não altera o PATH global e usa `setlocal`. Ele gera resultados em **`testes_locais`**, sem sobrescrever o histórico da raiz. A primeira execução local começa um estado separado; execuções locais seguintes reaproveitam esse estado separado. A instalação portátil do FFmpeg e o teste numa TV física não foram executados neste servidor Linux.

Abra `testes_locais\lista_confirmada.m3u` no VLC para testar na sua conexão brasileira. **O `.bat` não agenda execuções no Windows**: o agendamento solicitado está no GitHub Actions.

## Executar em Linux/macOS ou pelo terminal

Com Python 3.11+ e FFmpeg instalados, a partir da pasta do projeto:

```bash
python -m venv .venv
# Ative o ambiente virtual conforme seu sistema.
python -m pip install -r requirements.txt
python -m playwright install chromium
python -m unittest discover -s tests -v
python gerar_m3u.py --browser-audit --workers 16 --seconds 4 --timeout 35
```

Em Linux pode ser necessário instalar bibliotecas do navegador; o workflow faz isso automaticamente. Sem navegador, é possível executar `python gerar_m3u.py`, que coleta o catálogo integral e testa reprodução, mas não faz a conferência visual dos filtros. O workflow entregue sempre usa a auditoria.

Opções úteis: `--output testes_locais`, `--workers 8`, `--ffmpeg CAMINHO`. Evite aumentar a concorrência desnecessariamente. O pacote entregue foi testado com 24 tarefas simultâneas, com limite de 30 segundos por tentativa; a rotina periódica usa 16 tarefas e 35 segundos.

## Diagnóstico

- **Erro ao coletar:** consulte o log da execução; estado/listas anteriores ficam preservados.
- **HTTP 403/451, timeout ou DNS:** status inconclusivo; pode depender de IP/rede/geo. Não significa automaticamente canal encerrado.
- **HTTP 404 ou conteúdo inválido:** falha conclusiva da rodada; remoção só após atingir 6.
- **Funciona no VLC, não na TV:** confira codecs, HTTPS, necessidade de cabeçalhos e sessão. A lista não fornece proxy nem transcodificação.
- **Actions não publica:** confira permissões de escrita, regras de proteção da branch e alterações simultâneas. O artefato `resultado-tvonlinehd-*` guarda os arquivos disponíveis por 14 dias; numa falha de coleta, esses arquivos podem ainda ser os da rodada anterior.
- **Atualização manual conta como rodada:** cada execução válida que testa e salva resultados conta, mesmo acionada antes de 6 horas. Os testes unitários nunca alteram o estado real.

Não há FFmpeg, navegador, ambiente virtual ou dependências binárias dentro do ZIP; eles são instalados no ambiente de execução. Não envie `.venv`, `.browsers` nem pastas de testes locais ao GitHub.
