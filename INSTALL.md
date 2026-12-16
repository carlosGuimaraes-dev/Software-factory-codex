# Instalação assistida pelo Codex

Abra o Codex no repositório de destino e forneça o caminho absoluto deste diretório extraído com a instrução abaixo.

> Instale a Software Factory para Codex a partir desta pasta seguindo INSTALL.md. Descubra os comandos reais de validação no projeto e valide a instalação localmente. Não publique, não altere o GitHub e não execute a fila.

## Procedimento para o agente instalador

1. Confirme o checkout principal com Git, Python 3.10 ou superior, Bash, Codex CLI autenticado e GitHub CLI autenticado. O ambiente precisa oferecer `fcntl`, como macOS ou Linux. Confira `codex exec --help` para os argumentos usados em `factory/bin/run`. Verifique se o repositório selecionado pelo gh corresponde ao origin. Identifique a branch padrão e o método de merge permitido. Não altere configurações globais.
2. Copie `factory/` e `.agents/skills/factory/` com os mesmos caminhos relativos. Não copie jobs, worktrees ou caches. Preserve arquivos existentes e sinalize conflitos. Garanta execução com `chmod +x factory/checks.sh factory/bin/{job,route,gate,run}` em Bash. Acrescente `/factory/jobs/` e `/.worktrees/` ao .gitignore existente sem duplicar entradas.
3. Em `factory/config.json`, ajuste `base_branch` e `merge_method`. Preserve `auto_merge: false` e `concurrency: 1` salvo pedido explícito. Revise os caminhos protegidos, que também bloqueiam inclusões. Em `factory/checks.sh`, substitua o aviso provisório e o `exit 1` pelas verificações reais do projeto. Obtenha os comandos de AGENTS.md, scripts, CI e arquivos de build. Preserve `set -euo pipefail`. Não use modos interativos, correções automáticas nem testes fictícios. Considere as dependências de uma worktree limpa.
4. Execute os testes do pacote na pasta extraída. No destino, valide `python3 -m json.tool factory/config.json`, `git check-ignore factory/jobs/x .worktrees/x`, `bash factory/checks.sh` e `factory/bin/run`. Verifique o diff. Se faltarem dependências ou testes reais, registre a limitação e mantenha a execução bloqueada. Não faça commit, push, criação de rótulos ou execução com `--apply` durante a instalação local.
5. Informe o que foi instalado e o que falta para a ativação. A instalação deve estar disponível na branch remota de base antes de rodar com as worktrees. Se houver autorização posterior para ativar, confira os rótulos e crie apenas os ausentes com os comandos a seguir. A execução da fila é uma ação separada.

```bash
gh label create factory --color 5319E7 --description "Processar pela fábrica"
gh label create factory:needs-info --color FBCA04 --description "Aguardando o autor"
gh label create factory:needs-human --color D93F0B --description "Aguardando decisão humana"
```

Para o primeiro piloto, escolha uma issue pequena e mantenha o merge manual. O comando de execução está no README.
