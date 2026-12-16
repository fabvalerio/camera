# Camera Monitor 4.2

Painel HLS autenticado, gravação opcional e PTZ ONVIF. Docker Compose.

## Instalação / atualização
Clone o repositório ou execute git pull. Copie .env.example para .env se ainda não existir; em atualização, acrescente as novas variáveis manualmente. Configure PANEL_USER e PANEL_PASSWORD (mínimo 12 caracteres), diferentes das credenciais da câmera. Configure CAMERA_RTSP_URL e ONVIF_HOST, ONVIF_PORT, ONVIF_USER e ONVIF_PASSWORD. Na URL RTSP codifique # como %23; na senha ONVIF use o caractere original dentro de aspas simples. Porta 80, usuário admin e /onvif1 são hipóteses, confirme no equipamento.

```sh
docker compose config --quiet
docker compose up -d --build --remove-orphans
docker compose ps
docker compose logs -f mediamtx
```

Por padrão o painel escuta apenas 127.0.0.1:8080. Use proxy HTTPS autenticado ou túnel SSH; para acesso por Tailscale configure PANEL_BIND com o IP Tailscale da VPS. O navegador solicita usuário e senha. O MediaMTX não publica portas diretamente; o backend autentica também os pedidos HLS e PTZ. A versão usa HLS em vez de WebRTC para manter toda a transmissão atrás da autenticação. HLS pode ter atraso.

## Gravação
RECORD_ENABLED=true ativa o gravador. RECORD_MODE=continuous grava continuamente; motion guarda segmentos com mudanças de cena detectadas por FFmpeg (heurística, pode falhar com movimento pequeno ou luz variável); disabled desativa. RECORD_STORAGE=local ou r2. Segmentos MP4 de cinco minutos por padrão. Limite de 10 GB decimais e 10 dias, configuráveis para valores menores. O worker remove os mais antigos antes de salvar cada segmento. Use uma única instância do gravador e bucket exclusivo; não grave por outros aplicativos. Arquivos temporários ficam em ./recordings; falhas de upload bloqueiam novas capturas até recuperação, evitando fila crescente. A limpeza ocorre enquanto o worker está ativo, inclusive quando gravação desativada. Configure também lifecycle R2 de 10 dias como proteção adicional. O limite é dos vídeos gerenciados, não da conta inteira nem dos temporários. Gravações podem durar menos de 10 dias por causa do limite de espaço.

## Cloudflare R2
Crie bucket privado camera-monitor, gere credenciais S3 com leitura e escrita restritas ao bucket, configure R2_ACCOUNT_ID, R2_ACCESS_KEY_ID, R2_SECRET_ACCESS_KEY e R2_BUCKET no .env e RECORD_STORAGE=r2. Não habilite acesso público. O histórico usa links assinados de cinco minutos, que podem ser usados por quem os possuir até expirar. Não compartilhe links. Não há migração automática de gravações antigas. Configure HTTPS para acesso externo. Confira custos e franquia da conta Cloudflare.

## PTZ
Setas enviam movimentos curtos ONVIF e parada. Requer suporte a ContinuousMove e Stop. Confirme porta ONVIF (pode ser diferente da RTSP). Não há zoom nesta versão. A câmera deve estar na mesma rede alcançável pelo host Docker.

## Segurança
HTTP Basic autentica todas as rotas, mas HTTP não cifra credenciais nem vídeo. Use apenas LAN confiável ou VPN privada; para acesso remoto configure HTTPS com proxy reverso e restrinja a porta 8080. Não encaminhe portas no roteador. Não publique .env ou gravações. A autenticação usa uma conta única; não há gestão de usuários. Para encerrar sessão Basic, feche o navegador ou limpe suas credenciais.

## Validação
Teste senha incorreta (401), reprodução autenticada, setas PTZ e geração de arquivos com gravação habilitada. Não testado com câmera física. H.264 recomendado para HLS.

## IA na VPS (experimental)
Instale Tailscale na VPS e em um dispositivo Linux sempre ligado na rede da câmera. No dispositivo residencial habilite encaminhamento IP e anuncie a sub-rede real (exemplo: sudo tailscale up --advertise-routes=192.168.1.0/24). Aprove a rota no painel Tailscale; na VPS execute sudo tailscale set --accept-routes=true. Restrinja ACLs à VPS e câmera. Verifique RTSP/ONVIF a partir da VPS e do Docker. Não abra portas da câmera na internet.

Use VPS x86-64 com ponto de partida de 4 vCPU e 8 GB RAM; meça desempenho. Frigate CPU a 3 FPS, sem GPU. Ajuste resolução de detecção e FPS em frigate/config.yml conforme desempenho. Configure AI_ENABLED=true, RECORD_ENABLED=true, RECORD_MODE=ai, RECORD_STORAGE=r2 e credenciais. Execute:
```sh
docker compose -f compose.yaml -f compose.ai.yaml up -d --build --remove-orphans
docker compose -f compose.yaml -f compose.ai.yaml logs -f frigate recorder
```
Frigate não publica portas; painel usa API interna. O modo ai seleciona segmentos com eventos de objetos que coincidam com o intervalo gravado. Não é gravação sem lacunas: análise, upload, atraso dos eventos e reconexão podem perder trechos. Se API falhar o segmento é descartado e o worker registra erro. Use modo continuous se não puder perder eventos. Fotos e banco de eventos ficam em volumes locais do Frigate; não entram no limite de vídeos R2. Histórico no painel cobre 24h, até 1000 eventos consultados. Não inclui reconhecimento facial, placas nesta versão. OpenVINO é uma otimização futura, não habilitada. Não validado em VPS real nem com câmera física.

## 4.1 — Telegram e zonas
Crie um bot com @BotFather no Telegram, envie /start ao bot e obtenha seu chat ID pela API getUpdates em ambiente privado. Configure TELEGRAM_ENABLED=true, TELEGRAM_BOT_TOKEN e TELEGRAM_CHAT_ID. Nunca publique o token. O serviço notifier consulta eventos a cada 15 segundos, deduplica IDs em SQLite persistente e aplica intervalo mínimo por tipo de objeto (60 segundos padrão). Pode atrasar ou perder eventos em indisponibilidade prolongada; não é sistema de alarme certificado. TELEGRAM_SEND_PHOTO=true envia fotografia ao Telegram (terceiro externo), desativado por padrão. Use chat privado. TELEGRAM_LABELS filtra tipos e TELEGRAM_ZONES filtra zonas somente dos alertas.

Para zonas, edite frigate/config.yml e descomente o exemplo entrada, ajustando coordenadas normalizadas à imagem real. Não há editor gráfico nesta versão. AI_REQUIRED_ZONES=entrada restringe eventos do painel e gravação AI; vazio aceita todas. TELEGRAM_ZONES=entrada restringe alertas adicionalmente. PTZ altera o enquadramento e invalida zonas fixas: use posição fixa ou recalibre. Reinicie com docker compose -f compose.yaml -f compose.ai.yaml up -d --build e docker compose -f compose.yaml -f compose.ai.yaml restart frigate. Consulte logs notifier e teste passando pela zona. Não validado com câmera, VPS ou bot reais.

## 4.2 — Rastreamento PTZ experimental
AI_AUTO_TRACKING=false por padrão. Para testar, habilite AI_ENABLED=true e AI_AUTO_TRACKING=true, confirme PTZ manual e ajuste TRACK_WIDTH/HEIGHT à resolução detect do Frigate. Suba com ambos os arquivos Compose. MQTT interno sem portas publicadas transporta eventos de pessoas; não identifica indivíduos. Tracker usa caixa de detecção recente, zona morta central de 18%, velocidade 0.15, pulsos de 250 ms, intervalo mínimo de 2 segundos e parada ONVIF. Setas manuais suspendem o automático por 30 segundos; botão parar desativa o automático até reativação no painel. Estado compartilhado em volume e lock entre processos. O painel indica configuração, não saúde do worker. Sem retorno automático à posição inicial. Não use zonas fixas simultaneamente: o enquadramento muda. Verifique sentido dos eixos e suporte a ContinuousMove, Timeout e Stop antes de habilitar; desligue se comportamento incorreto. Não exponha MQTT. Teste supervisionado; não validado com câmera física, VPS ou eventos reais. MQTT/Frigate pode não fornecer atualizações suficientemente frequentes para seguimento fluido. Consulte logs tracker.
