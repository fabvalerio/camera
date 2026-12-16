# Camera Monitor 3.0

Painel HLS autenticado, gravação opcional e PTZ ONVIF. Docker Compose.

## Instalação / atualização
Clone o repositório ou execute git pull. Copie .env.example para .env se ainda não existir; em atualização, acrescente as novas variáveis manualmente. Configure PANEL_USER e PANEL_PASSWORD (mínimo 12 caracteres), diferentes das credenciais da câmera. Configure CAMERA_RTSP_URL e ONVIF_HOST, ONVIF_PORT, ONVIF_USER e ONVIF_PASSWORD. Na URL RTSP codifique # como %23; na senha ONVIF use o caractere original dentro de aspas simples. Porta 80, usuário admin e /onvif1 são hipóteses, confirme no equipamento.

```sh
docker compose config --quiet
docker compose up -d --build --remove-orphans
docker compose ps
docker compose logs -f mediamtx
```

Abra http://IP_DO_SERVIDOR:8080. O navegador solicita usuário e senha. O MediaMTX não publica portas diretamente; o backend autentica também os pedidos HLS e PTZ. A versão usa HLS em vez de WebRTC para manter toda a transmissão atrás da autenticação. HLS pode ter atraso.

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
