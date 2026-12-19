# Prompt para o Claude Code

Cole o bloco abaixo no Claude Code, **com o terminal aberto na pasta do repositório**
(`C:\Users\erick\Projetos\braco-seta-esp32`) e este pacote descompactado em um lugar fora do repositório
(por exemplo `C:\Users\erick\Downloads\braco-seta-esp32-pacote`).

---

```
Quero organizar e versionar o repositório do braço SETA (ESP32). Você está na raiz do repositório.
O pacote com todos os arquivos das versões, o histórico de decisões e os scripts está em:
  <CAMINHO_DO_PACOTE>   (troque pelo caminho real; leia o DECISOES.md e o LEIA-ME.md dele primeiro)

OBJETIVO
Um histórico git limpo em que cada versão da caixa (v7 a v13) é um commit com tag, com os arquivos STEP/STL/imagens
daquela versão, e não os scripts que geraram os modelos na raiz do projeto. Os scripts ficam guardados à parte.

REGRAS
- Antes de qualquer alteração: git status, git log --oneline --all, git remote -v, git tag, e leia README.md e .gitignore atuais.
  Me mostre um resumo e o plano. Espere eu aprovar antes de commitar.
- Faça backup: crie a branch `backup/antes-da-reorganizacao` no estado atual.
- Trabalhe numa branch nova `reorganizacao`. NÃO faça push, NÃO reescreva histórico (sem rebase, sem force, sem filter-branch).
- Não apague arquivos que já existem no repositório sem me perguntar; se um arquivo do pacote for igual a um existente, mantenha o do repositório.
- Mensagens de commit em português, no formato "tipo(escopo): resumo" e com um corpo curto explicando o porquê (use o DECISOES.md).
- Commits pequenos e por assunto. Não misture firmware, mecânica e docs no mesmo commit.

ESTRUTURA ALVO
  mecanica/modelo_original/            STEP original da FABRI
  mecanica/base_nova/vN/               STEP, STL de impressão e imagens da versão (v7..v13, v12_1, v12_2; v2_a_v6 e original_v1 também)
  mecanica/garra/, mecanica/logo/, mecanica/stl_pecas/, mecanica/imagens/
  firmware/ (v1, v2, esp8266, tema_seta)
  fontes_cad/                          scripts que geram a caixa e a montagem, logs de verificação (ficam em um commit próprio)
  docs/                                documentação do firmware e histórico
  DECISOES.md, README.md
Se o repositório já usa outra organização (por exemplo mecanica-e-firmware-v1/base_nova/vNN), prefira a existente e só
complete o que falta. Me diga o que decidiu e por quê.

PASSOS
1. Diagnóstico (somente leitura) e plano. Pare e espere minha aprovação.
2. Arquivos grandes: os STEP têm 3 a 17 MB cada (~190 MB no total). Verifique se o git lfs está instalado. Proponha
   rastrear *.step e *.stl com Git LFS (git lfs track) ANTES de adicionar as versões. Só ative se eu aprovar.
   Se eu não quiser LFS, avise o tamanho final do repositório.
3. Um commit por versão da caixa, em ordem cronológica, cada um criando mecanica/base_nova/vN com o conteúdo do pacote:
   - v7, v8, v9, v10, v11, v12, v12_1, v12_2, v13
   Use a seção correspondente do DECISOES.md como corpo da mensagem.
   Depois de cada commit, crie a tag anotada:
     caixa-v7, caixa-v8, caixa-v9, caixa-v10, caixa-v11, caixa-v12, caixa-v12.1, caixa-v12.2, caixa-v13
   (a tag anotada leva uma frase com o que mudou). Marque a v13 como a versão atual no README. Se já houver tags, não
   mova nenhuma: me avise do conflito.
4. Firmware: um commit por versão se o histórico já não tiver isso (v1, v2, esp8266, tema_seta), com tags opcionais
   `fw-v1`, `fw-v2`, `fw-v2-esp8266`.
5. Um commit para fontes_cad/ (scripts e logs), com mensagem explicando que são os geradores paramétricos
   (CadQuery) e como regenerar (ver o fim do DECISOES.md).
6. Um commit para docs/ e DECISOES.md. Atualize o README.md com: o que é o projeto, tabela de versões da caixa
   (versão, o que mudou, status), lista de materiais (BOM), pinagem, como regenerar, como imprimir (orientação, material,
   insertos M3) e pendências. Não invente nada que não esteja no DECISOES.md; marque como [ESTIMADO] o que lá é estimado.
7. .gitignore: adicione __pycache__/, *.log temporários e arquivos de CAD temporários (*.f3d.bak, *.tmp). NÃO ignore *.step.
8. Verificação final: git log --oneline --decorate --graph, git tag -n, git status limpo, e uma checagem de que os arquivos
   de cada tag batem com os do pacote (compare por hash ou por tamanho). Me mostre o resultado.
9. Pergunte se eu quero abrir um Pull Request ou fazer push. Não faça push por conta própria.

COISAS A NÃO ESQUECER
- A v12_2 foi corrigida pela v13 (medidas erradas na v12_2). Deixe isso claro no README e na tag.
- A v13 AINDA NÃO FOI IMPRESSA nem montada; o firmware nunca foi testado com o braço real.
- Se algo no repositório conflitar com este plano, pare e pergunte.
```

---

## Como usar

1. Descompacte `braco-seta-esp32-pacote.zip` fora do repositório.
2. Abra o terminal em `C:\Users\erick\Projetos\braco-seta-esp32` e rode `claude`.
3. Cole o prompt (troque `<CAMINHO_DO_PACOTE>`).
4. Revise o plano que ele mostrar antes de aprovar os commits.
