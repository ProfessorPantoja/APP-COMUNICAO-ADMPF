# Alerta Igreja (MVP Local)

Sistema simples para chamar setores da equipe com **beep + indicador visual**, sem voz e sem chat.

## O que faz
- Entrar com `Nome + Setor`.
- Salva `Nome + Setor` no celular para facilitar proximos acessos.
- Enviar alerta para outro setor.
- Setor destino recebe beep e visual.
- Alerta fica pendente ate confirmar.
- Mostra status `Conectado/Desconectado`.
- Botao `Testar Som`.
- Anti-spam:
  - normal: 10s
  - urgente: 30s
  - urgente so para `PASTOR` e `PORTARIA`

## Rodar
```bash
python3 server.py
```

## Acessar
- No PC: `http://127.0.0.1:8080`
- No celular (mesmo Wi-Fi): `http://IP_DO_PC:8080`

Exemplo para descobrir IP no Linux:
```bash
hostname -I
```

## Uso no culto (simples)
1. Antes de comecar, cada obreiro abre o link.
2. Preenche nome e setor.
3. Deixa a tela aberta.
4. Recebeu alerta, toca **Confirmar**.

## Setores atuais
- PASTOR
- PORTARIA
- SOM
- MIDIA
- OBREIROS

Para mudar setores, edite a lista `SECTORS` em `server.py`.
