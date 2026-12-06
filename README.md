# Rio do Sul 2050 | Gestão técnica de transportes

**v1.0.0** — aplicação pessoal de acompanhamento da consultoria especializada. Não é o portal institucional do Programa.

## Instalação no GitHub + Streamlit Community Cloud

1. Extraia o ZIP. No GitHub, crie um repositório chamado `rio-do-sul-2050-transportes`. Recomenda-se **Private**, pois o catálogo contém referências a uma agenda de trabalho. Não inclua PDFs originais, planilhas municipais ou backups pessoais nesse repositório.
2. Faça upload do **conteúdo** da pasta (não da pasta como subdiretório): `app.py`, `catalogo.py`, `storage.py`, `exportacao.py`, `requirements.txt`, `README.md`, `test_core.py`, `.gitignore` e `.streamlit/config.toml` (arquivos/pastas ocultos podem ser ignorados pelo Explorador; o config é opcional). O `app.py` deve estar na raiz. Alternativamente, utilize GitHub Desktop ou git.
3. No Streamlit Community Cloud (https://share.streamlit.io/), entre com GitHub, selecione **Create app / Deploy a public app from GitHub** (o texto da interface pode variar; escolha deploy a partir de repositório existente), informe repositório, branch `main`, arquivo `app.py`. Se privado, autorize acesso e configure visibilidade restrita no Streamlit. A privacidade do repositório não garante por si só a privacidade da aplicação.
4. Em **Advanced settings → Secrets**, configure `app_password` se a aplicação não estiver restrita à sua conta. Use senha longa exclusiva. Clique em Deploy. Não publique segredo no GitHub.
5. Na primeira abertura, navegue em A → Produtos e B → Visitas. O catálogo inicial contém 6 produtos, 40 atividades, 39 solicitações e 11 compromissos. Nenhum andamento foi marcado como concluído.

## Como usar (recomendação)

- Seção A: comece pelo D1. Expanda a atividade, leia método e saída, marque os itens verificados e informe status, notas, prazo e referência de evidência. Clique **Salvar atividade**. Conclusão física e validação da entrega são controles separados. O avanço é a proporção de atividades concluídas entre aplicáveis; não é medição contratual nem percentual financeiro.
- Em cada produto, registre protocolo e validação e baixe o roteiro HTML, que pode ser aberto offline no navegador e impresso/salvo em PDF pelo navegador. No Excel global, filtre pendências e checklists.
- Seção B: selecione a primeira visita e cada compromisso. Use a fala de abertura, sequência, perguntas, dados solicitados, resultado esperado. Marque o que foi abordado e salve a ata. Atualize a matriz de dados vinculada. Registre observações de campo (referências de fotos, não upload) e encaminhamentos com responsáveis e prazo. Novas visitas e compromissos podem ser cadastrados.
- Controle de horas: atribua as horas de preparação, presença e consolidação ao produto pertinente. O limite proposto é de 250 h; os deslocamentos não integram honorários. Evite lançar períodos simultâneos duas vezes.
- A matriz de dados é inicial e deve ser cruzada com o pedido oficial de 20/11. Não há acesso a esse pedido completo. Status da agenda, datas individuais e métodos sugeridos não equivalem a decisões contratuais.

## Persistência — escolha recomendada

Por padrão, o programa mantém registros na **sessão atual**. Fechar, recarregar ou reiniciar o app pode perder dados. **Salvar atividade** atualiza a sessão, não o servidor permanente. Use **Baixar backup completo (JSON)** após cada bloco de trabalho e restaure pela barra lateral ao retornar. O Excel é relatório de acompanhamento, não substitui o JSON para restauração. Não dependa do disco do Streamlit Cloud.

Para persistência entre dispositivos e sessões, habilite a opção de repositório **privado e separado** no GitHub. O aplicativo lê automaticamente o progresso no início e grava somente quando você clicar **Salvar progresso no GitHub**. Não é sincronização automática. O app verifica se o repositório é privado e compara o SHA remoto antes de gravar para impedir sobrescrita concorrente. Em caso de conflito, baixe JSON, recarregue e reconcilie os registros manualmente.

1. Crie um segundo repositório **Private**, por exemplo `rio-do-sul-2050-dados`. Inicialize com README e branch `main`.
2. Crie no GitHub um fine-grained personal access token com acesso somente a esse repositório e permissão **Contents: Read and write**. Metadata: Read (padrão). Defina expiração. Nunca envie o token pelo chat ou commit.
3. Em configurações da aplicação Streamlit → Secrets, insira o modelo abaixo, substituindo os valores. O arquivo `progresso.json` será criado no primeiro salvamento. O app exige `app_password` para ativar o armazenamento remoto.

```toml
app_password = "SUA_SENHA_LONGA_EXCLUSIVA"

[github]
repo = "SEU_USUARIO/rio-do-sul-2050-dados"
branch = "main"
path = "progresso.json"
token = "SEU_TOKEN_DE_ACESSO_RESTRITO"
```

4. Após configurar, abra o app, entre com senha e confirme a indicação de versão remota identificada. Registre alterações, clique **Salvar progresso no GitHub** e baixe backup local regularmente. Se um token expirar, atualize os Secrets.

O GitHub conserva histórico de commits. Não armazene dados pessoais sensíveis, credenciais, documentos sigilosos ou material cujo armazenamento externo não tenha autorização institucional. Para ambiente corporativo, prefira infraestrutura e controle de acesso aprovados pela FEPESE. O password é uma proteção simples, não substitui autenticação institucional ou isolamento multiusuário; a aplicação é de uso individual. Todos que tiverem acesso à mesma instância com persistência remota verão os mesmos registros. Evite publicar o app. Se a FEPESE não autorizar GitHub para dados, permaneça em modo sessão com JSON em local institucional autorizado.

## Execução local (Windows / PowerShell)

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Para habilitar armazenamento remoto local, crie `.streamlit/secrets.toml` usando o modelo acima. O `.gitignore` exclui esse arquivo.

## Conteúdo e escopo

Base: Plano de Trabalho preliminar FEPESE (setembro de 2026); Proposta Técnico-Comercial Revisada (29/10/2026), D1–D6; planilha de agenda da 1ª visita. Os arquivos-fonte originais não integram o pacote. Os 11 compromissos incluem a reunião geral adicional de 07/12 às 14h e o retorno de 09/12 às 18h (não é reunião). Os conflitos de horário e divergências de atribuição são destacados. O recorte de escopo, método e marcos individuais deve ser validado com coordenação.

## Testes

`python -m unittest -v test_core.py` executa testes de catálogo, progressos, backup, exportação e persistência (mock). A interface depende do Streamlit; nesta sessão de produção não foi possível instalar a biblioteca por restrição de rede, então não houve teste interativo ou deploy real. Os módulos foram compilados e a lógica principal foi testada. A primeira execução no Streamlit é a validação de integração.
