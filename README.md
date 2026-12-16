# Camera Monitor 2.0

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
RECORD_ENABLED=true ativa gravação contínua; false desativa. RECORD_RETENTION=168h mantém sete dias por padrão. Arquivos fMP4 em ./recordings. Após editar .env execute docker compose up -d. O indicador mostra configuração, não confirma escrita em disco. Verifique logs e arquivos. Monitore espaço em disco; gravações anteriores podem permanecer quando a gravação estiver desabilitada.

## PTZ
Setas enviam movimentos curtos ONVIF e parada. Requer suporte a ContinuousMove e Stop. Confirme porta ONVIF (pode ser diferente da RTSP). Não há zoom nesta versão. A câmera deve estar na mesma rede alcançável pelo host Docker.

## Segurança
HTTP Basic autentica todas as rotas, mas HTTP não cifra credenciais nem vídeo. Use apenas LAN confiável ou VPN privada; para acesso remoto configure HTTPS com proxy reverso e restrinja a porta 8080. Não encaminhe portas no roteador. Não publique .env ou gravações. A autenticação usa uma conta única; não há gestão de usuários. Para encerrar sessão Basic, feche o navegador ou limpe suas credenciais.

## Validação
Teste senha incorreta (401), reprodução autenticada, setas PTZ e geração de arquivos com gravação habilitada. Não testado com câmera física. H.264 recomendado para HLS.
