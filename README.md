# Camera Monitor

Painel local para câmera Yoosee via RTSP, MediaMTX e Nginx. Sem Laravel ou banco de dados.

## Instalação

Em um computador com Docker Compose conectado à mesma LAN da câmera:

```sh
git clone https://github.com/fabvalerio/camera.git
cd camera
cp .env.example .env
```

Edite .env: informe a URL RTSP completa e LAN_HOST (IP do computador que executa Docker, não o IP da câmera). Codifique caracteres especiais da senha na URL: # vira %23, @ vira %40. Nunca publique .env.

O usuário admin, porta 554 e caminho /onvif1 são hipóteses; confirme no VLC ou via descoberta ONVIF. Experimente /onvif2 se necessário.

```sh
docker compose config --quiet
docker compose up -d
docker compose ps
docker compose logs -f mediamtx
```

Abra http://IP_DO_SERVIDOR:8080 no navegador do celular ou computador. WebRTC usa TCP 8889 e UDP 8189; HLS usa TCP 8888. O player interno do MediaMTX gerencia a reprodução e tentativas de reconexão. O botão Reconectar reinicia o player. HLS tem maior latência. Se o vídeo não tocar, verifique o codec (H.264 recomendado), firewall e endereço RTSP.

## Segurança

Somente rede privada confiável. Não há autenticação no painel nem nos players nesta versão; qualquer pessoa com acesso às portas pode visualizar o vídeo. Restrinja acesso no firewall do host, considerando as regras de publicação do Docker. Não encaminhe portas no roteador. Para acesso externo use VPN privada e configure o endereço VPN em LAN_HOST quando necessário. Não publique credenciais ou logs sensíveis. Reserve o IP da câmera e do servidor no DHCP.

## Limitações

Versão inicial com uma câmera, sem gravação, captura ou PTZ. Para outras câmeras, adicione caminhos no MediaMTX e players correspondentes. Não validado com a câmera física; confirme a URL e os codecs no ambiente local.
