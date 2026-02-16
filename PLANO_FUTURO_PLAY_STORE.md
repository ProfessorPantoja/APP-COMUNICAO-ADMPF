# Plano Futuro - Google Play (depois)

## Contexto atual
- O projeto atual funciona como `server + client` local e ja resolve o problema da igreja.
- Nao vamos mexer nisso agora.
- Este arquivo guarda o plano para, no futuro, virar app de loja.

## Objetivo futuro
Levar o app para Android (Google Play), mantendo simplicidade e baixo custo de manutencao.

## Caminho recomendado (mais rapido)
1. Colocar backend online com HTTPS (Render, Railway, VPS, etc.).
2. Manter frontend web e transformar em PWA instalavel.
3. Empacotar Android com TWA (Trusted Web Activity) e gerar `.aab`.
4. Publicar no Play Console.

## Por que esse caminho
- Mais rapido que reescrever tudo em Flutter/React Native agora.
- Reaproveita o que ja existe.
- Facilita evolucao gradual.

## Checklist quando for retomar
1. Criar conta de desenvolvedor no Google Play Console.
2. Preparar `manifest`, icones, splash e service worker (PWA).
3. Subir backend com dominio e SSL.
4. Configurar TWA e gerar arquivo `.aab`.
5. Preencher Data safety e Privacy policy.
6. Publicar em teste (internal/closed) antes de producao.

## Regras importantes (confirmar na hora de executar)
- App novo deve ser enviado em formato AAB.
- Conta pessoal nova pode exigir ciclo de teste fechado antes da producao.
- Para itens digitais pagos dentro do app, usar Google Play Billing.
- Politicas e exigencias podem mudar; validar novamente no momento da execucao.

## Riscos/Trabalho esperado
- Vai dar trabalho sim (infra + politicas + publicacao), mas e totalmente viavel.
- O maior trabalho nao e codigo: e compliance de publicacao e operacao.

## Fontes oficiais para consultar depois
- App testing: https://support.google.com/googleplay/android-developer/answer/14151465
- Android App Bundle (AAB): https://support.google.com/googleplay/android-developer/answer/9844279
- Data safety / privacy: https://support.google.com/googleplay/android-developer/answer/10787469
- Trusted Web Activity: https://developer.chrome.com/docs/android/trusted-web-activity/
- Billing (digital goods): https://developer.chrome.com/docs/android/trusted-web-activity/billing
- Developer verification: https://developer.android.com/developer-verification/guides/early-access

## Quando voltar para esse tema
Pedir: "retomar plano Play Store do arquivo PLANO_FUTURO_PLAY_STORE.md"
