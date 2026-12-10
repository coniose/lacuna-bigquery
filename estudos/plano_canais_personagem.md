# Plano de estudo: canais com personagem duram, ou estão condenados?

Estudo local, na Skynet, com o seu login atual (OAuth e ADC). Nada de conta de serviço nem Railway: se o estudo virar rotina, aí ele vai pro Railway. Nada foi coletado ainda.

## 1. A pergunta
"Essa fórmula de fato perdura ou a gente está condenado?" Em termos testáveis: canais sem rosto, com um personagem fixo (como o Lacuna), mantêm audiência ao longo de meses e anos tão bem quanto canais com rosto do mesmo nicho? E o personagem (visual e voz) vira marca, ou o público vem só pelo assunto?

## 2. Hipóteses
- **H1, desgaste:** a mediana de views por vídeo dos canais de personagem cai mais rápido, de um semestre pro outro, do que a dos canais com rosto.
- **H2, sobrevivência:** canais de personagem param de postar (90 dias sem vídeo) mais cedo do que canais com rosto.
- **H3, marca:** nos canais de personagem, a parte dos comentários que fala do personagem ou da voz é alta o bastante (acima de uns 5%) e vem junto com audiência mais estável.
- **H4, cauda longa:** vídeos de personagem com mais de 90 dias continuam ganhando views por dia no mesmo ritmo dos vídeos com rosto.
- **H5, hype + clássicos (secundária):** canais que misturam assunto do momento (GTA 6) com clássicos (Pokémon, Mario) mantêm audiência melhor que os que só seguem o hype.

Cada hipótese tem que ser escrita com o critério de "sim" ou "não" antes de olhar os dados (seção 8).

## 3. Amostra
- **Nicho:** curiosidades e cultura de games, em português, pra comparar igual com igual. Depois, se der certo, repetir em inglês.
- **Três grupos, 30 canais cada (90 no total):**
  - **Personagem:** um personagem fixo apresenta os vídeos, com visual e voz próprios (animado, 3D, VTuber, mascote). Subgrupo: personagem feito com IA.
  - **Rosto:** a pessoa aparece na câmera em boa parte dos vídeos.
  - **Sem rosto, sem personagem:** narração sobre imagens, compilações, gameplay sem câmera.
- **Estratos dentro de cada grupo:** tamanho (10 mil a 100 mil inscritos, 100 mil a 1 milhão, mais de 1 milhão) e idade (criado antes de 2022 ou depois). A idade importa porque H1 e H2 só dizem algo em canais com pelo menos 2 anos.
- **Como achar:** busca da API por palavras do nicho, mais canais que você já conhece (os 5 de comparação já estão no config). A API não tem mais "canais relacionados", então parte da lista sai na mão.
- **Como classificar:** ver 3 vídeos de cada canal (um antigo, um do meio, um recente). Você classifica; eu faço uma segunda classificação separada a partir de títulos, descrições e miniaturas; onde a gente discordar, você decide. Guardar a taxa de concordância.

## 4. O que a API pública mostra, e o que não mostra
**Mostra (YouTube Data API, canais dos outros):**
- Canal: data de criação, inscritos (arredondado, e alguns canais escondem), total de views, número de vídeos.
- Cada vídeo do histórico inteiro: data, duração (Short ou longo), views, likes, número de comentários, título, tags.
- Comentários públicos e respostas.

**Não mostra (só existe no Analytics do próprio canal):** retenção, porcentagem assistida, impressões, taxa de clique da miniatura, fontes de tráfego, tempo assistido, receita e histórico de inscritos. Então retenção dos concorrentes fica fora; o estudo mede audiência por views ao longo do tempo e por comentários.

## 5. Métricas
- **Desgaste (H1):** para cada canal, mediana de views por vídeo em cada semestre de publicação, dividida pela mediana do melhor semestre do canal. Só vídeos com mais de 180 dias, porque no Lacuna 96% das views de um Short chegam na primeira semana e os vídeos antigos já pararam de crescer. Shorts e vídeos longos separados.
- **Sobrevivência (H2):** meses desde o primeiro vídeo até o último, e se o canal está ativo hoje.
- **Cauda longa (H4):** fotografia semanal das views de vídeos com mais de 90 dias, por 8 a 12 semanas, e o ganho de views por dia.
- **Engajamento:** comentários por mil views e likes por mil views, por semestre.
- **Ritmo de postagem:** vídeos por mês, porque quem posta menos tende a perder audiência por isso e não pelo formato.

## 6. Comentários
- Por canal: 10 vídeos (5 recentes e 5 mais vistos), até 200 comentários de topo em cada.
- Classificar cada comentário em: fala do personagem ou do nome dele, fala da voz ou da narração, apego ao personagem ("amo esse personagem"), só sobre o assunto, pedido de vídeo, outro.
- Primeiro com uma lista de palavras ("voz", "narrador", nome do personagem); depois com um modelo local na RTX 5070 Ti; você confere à mão uma amostra de 200 pra medir o erro.
- Métrica: porcentagem de comentários sobre personagem ou voz, por grupo e por canal.
- Teste da sua opinião sobre a voz do Lacuna: a mesma classificação nos comentários do próprio Lacuna, mais a porcentagem assistida do Analytics, que já está no BigQuery. Se a voz é diferente, isso tem que aparecer nos comentários de quem não te conhece.

## 7. Cuidados
- **Viés de sobrevivência:** a busca acha quase só canais vivos. Canais que morreram somem da amostra, e isso faz a fórmula parecer melhor do que é. Pra reduzir: anotar canais que já foram citados como exemplo e conferir se ainda postam; e dizer na conclusão que ela vale "entre os canais que ainda existem".
- **Idade dos vídeos:** views acumuladas favorecem vídeos velhos; por isso comparar sempre na mesma idade.
- **Tamanho do canal:** comparar dentro do mesmo estrato de inscritos.
- **Hype:** o lançamento do GTA 6 infla todo mundo do nicho ao mesmo tempo; marcar os vídeos sobre GTA 6 e olhar com e sem eles.
- **Amostra pequena:** com 30 por grupo, só diferenças grandes aparecem. Resultado fraco quer dizer "não deu pra ver", não "não existe".
- **Regra do YouTube:** desde 15/07/2025 a monetização exclui conteúdo "inautêntico": produzido em massa, repetitivo, feito com modelo genérico, inclusive com IA. O YouTube diz que IA é aceita quando mostra a visão do criador, como um personagem e uma narrativa originais. Pro Lacuna, o personagem original conta a favor; o risco é a repetição de formato entre os Shorts. O estudo pode medir isso nos concorrentes (títulos e durações muito parecidos) e se canais assim perderam audiência depois de julho de 2025.

## 8. O que responde o "condenado?"
Critério combinado antes de ver os dados (você concordou em 10/12/2026; não mudar depois de ver os resultados):
- **Não condenado** se, nos canais de personagem com 2 anos ou mais: a queda de views por vídeo por semestre não for pior que a dos canais com rosto (diferença menor que 10 pontos percentuais por ano), a sobrevivência for parecida, e os comentários sobre personagem ou voz passarem de uns 5% nos canais que se mantêm.
- **Sinal de alerta** se os canais de personagem caírem bem mais rápido depois de 12 a 18 meses, pararem de postar mais cedo, e quase ninguém comentar sobre o personagem (o público veio pelo assunto e vai embora com ele).
- **Resposta do meio**, que é a mais provável: depende de como o canal é feito. Aí o valor está em descobrir quais características separam os de personagem que duram dos que somem (ritmo, mistura de hype com clássicos, vídeo longo, comentários sobre o personagem).

## 9. Custo e cota
- A API do YouTube é gratuita, com 10 mil unidades por dia. Listar canais, vídeos e comentários custa 1 unidade por chamada; a busca tem limite próprio de 100 chamadas por dia.
- Estimativa: histórico de 90 canais em torno de 4 mil unidades; comentários (90 × 10 vídeos × 2 páginas) em torno de 1,8 mil; cada fotografia semanal em torno de 4 mil. Cabe tudo no limite diário grátis.
- BigQuery: alguns megabytes, dentro do nível grátis. Custo esperado: zero.

## 10. Etapas
1. Semana 1: montar a lista de 90 canais e classificar (você + eu).
2. Semana 2: coletar histórico e comentários na Skynet; primeira leitura de H1, H2, H3 e H5.
3. Semanas 2 a 10: fotografia semanal (H4), rodada na Skynet enquanto for estudo.
4. Semana 10: leitura final com a resposta ao "condenado?" pelo critério da seção 8.
