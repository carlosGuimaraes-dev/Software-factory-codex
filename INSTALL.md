# Instalação assistida pelo Codex

## Instalação com o Codex

Na raiz do projeto que vai receber a fábrica, execute no terminal

```bash
codex 'Instale a Software Factory neste projeto seguindo o INSTALL.md de https://github.com/carlosGuimaraes-dev/Software-factory-codex. Use gh repo clone em uma pasta temporária.'
```

Se o Codex já estiver aberto no projeto, cole apenas o texto abaixo

```text
Instale a Software Factory neste projeto seguindo o INSTALL.md de https://github.com/carlosGuimaraes-dev/Software-factory-codex. Use gh repo clone em uma pasta temporária.
```

Escolha apenas uma das opções. O Codex adapta os testes ao projeto e valida a instalação localmente, sem publicar alterações nem iniciar a fila. O GitHub CLI (`gh`) precisa estar autenticado com acesso de leitura ao repositório de origem. Não é necessário baixar o ZIP.

## Origem dos arquivos para o agente instalador

O destino é o repositório em que o usuário abriu o Codex. Mantenha o terminal na raiz desse projeto. Se a cópia temporária já existe, use-a como origem e pule o clone. O comando de abertura acima é para o usuário. Nunca inicie outro Codex durante a instalação.

Para obter a origem pelo GitHub CLI, use Bash no projeto de destino

```bash
origem="$(mktemp -d)" &&
gh repo clone carlosGuimaraes-dev/Software-factory-codex "$origem" -- --depth 1 --branch main &&
git -C "$origem" rev-parse HEAD
```

Use o mesmo diretório de origem durante toda a instalação. Se o usuário já forneceu o ZIP extraído, use a pasta que contém este arquivo. Confirme que origem e destino são distintos. Se o clone falhar, resolva o acesso antes de copiar qualquer arquivo.

## Procedimento para o agente instalador

1. Confirme o checkout principal com Git, Python 3.10 ou superior, Bash, Codex CLI autenticado e GitHub CLI autenticado. O ambiente precisa oferecer `fcntl`, como macOS ou Linux. Confira `codex exec --help` para os argumentos usados em `factory/bin/run`. Verifique se o repositório selecionado pelo gh corresponde ao origin. Identifique a branch padrão e o método de merge permitido. Não altere configurações globais.
2. Copie da origem para o destino apenas `factory/` e `.agents/skills/factory/` com os mesmos caminhos relativos. Não copie jobs, worktrees ou caches. Preserve arquivos existentes e sinalize conflitos. Garanta execução com `chmod +x factory/checks.sh factory/bin/{job,route,gate,run}` em Bash. Acrescente `/factory/jobs/` e `/.worktrees/` ao .gitignore existente sem duplicar entradas.
3. Em `factory/config.json`, ajuste `base_branch` e `merge_method`. Preserve `auto_merge: false` e `concurrency: 1` salvo pedido explícito. Revise os caminhos protegidos, que também bloqueiam inclusões. Em `factory/checks.sh`, substitua o aviso provisório e o `exit 1` pelas verificações reais do projeto. Obtenha os comandos de AGENTS.md, scripts, CI e arquivos de build. Preserve `set -euo pipefail`. Não use modos interativos, correções automáticas nem testes fictícios. Considere as dependências de uma worktree limpa.
4. Na origem, execute `python3 -B -m unittest discover -s tests -v`. No destino, valide `python3 -m json.tool factory/config.json`, `git check-ignore factory/jobs/x .worktrees/x`, `bash factory/checks.sh` e `factory/bin/run`. Verifique o diff. Se faltarem dependências ou testes reais, registre a limitação e mantenha a execução bloqueada. Não faça commit, push, criação de rótulos ou execução com `--apply` durante a instalação local.
5. Informe a revisão de origem, quando disponível, o que foi instalado e o que falta para a ativação. A instalação deve estar disponível na branch remota de base antes de rodar com as worktrees. Se houver autorização posterior para ativar, confira os rótulos e crie apenas os ausentes com os comandos a seguir. A execução da fila é uma ação separada.

```bash
gh label create factory --color 5319E7 --description "Processar pela fábrica"
gh label create factory:needs-info --color FBCA04 --description "Aguardando o autor"
gh label create factory:needs-human --color D93F0B --description "Aguardando decisão humana"
```

Para o primeiro piloto, escolha uma issue pequena e mantenha o merge manual. O comando de execução está no README.
