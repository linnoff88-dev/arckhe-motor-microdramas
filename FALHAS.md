# FALHAS

| data | o que quebrou | menor correção | prompt \| infra |
|---|---|---|---|
| 2026-12-02 | chatterbox divagou no tom "educada": 8 palavras viraram 18 s, repetindo a frase e inventando palavras; o motor só barrava voz muda | `longa_demais()`: acima de 2,5 s + 1,1 s por palavra refaz (até 3 vezes) + teste | infra |
| 2026-12-01 | instalação nova sem voz feminina: papéis apontavam para refs rachel/bella que só existem nas máquinas ARCKHÉ AI | todos os papéis em refs criadas por `motor.py vozes` (Edge) + teste que barra papel sem ref criável; chave do Agnes por env/.env | prompt |
| 2026-11-30 | `estado.json` corrompido/perdido: threads de voz e animação gravando juntas com o mesmo `.tmp` | `.tmp` com pid+thread no nome e trava (RLock) no ler-alterar-gravar do estado; teste com 8 threads | infra |
| 2026-11-30 | Agnes vídeo 400 em todo clipe: a API passou a recusar `aspect_ratio` no modo keyframe | tirar `aspect_ratio`, quadro em JPEG, ler o corpo do erro e não repetir 400 `invalid_request` | infra |
| 2026-11-30 | piloto saiu com ~9 min no lugar de 5: 7–8 falas por cena e chatterbox lento (1,7 palavra/s) | teto de falas por cena no prompt (duração ÷ 4,5 s) + `vozes.ritmo` 1,15 e corte de silêncio no render | prompt + infra |
| 2026-11-30 | verificar acusou 3 "segredo usado sem saber" que eram revelação + uso na mesma cena | revelação declarada na própria cena conta para a cena; vira aviso, não erro | prompt |
| 2026-11-30 | LLM deu o mesmo papel de voz ao vilão e ao par romântico | `story.personagens` redistribui papel repetido | prompt |
| 2026-11-30 | trilha não baixou: `musica_v1.py` não lê o `.env` e o Pixabay não tem chave | `pipeline.trilha` exporta o `.env` do arckhevox e usa `--prefer freesound` | infra |
| 2026-11-30 | edge-tts 7.2.7 do venv do arckhevox: 403 da Microsoft | `uvx --from 'edge-tts>=7.4'`, isolado, sem mexer no arckhevox | infra |
