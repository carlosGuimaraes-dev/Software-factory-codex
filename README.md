# Software Factory para Codex CLI

Adaptação da [Software Factory v2 de ZazenCodes](https://github.com/zazencodes/zazencodes-season-3/tree/a6a3ba398ec91655f1232fee6c2540b6f3033839/src/software-factory-claude-code-v2).
A fábrica transforma issues do GitHub em pull requests.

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

O [guia de instalação](INSTALL.md) detalha as verificações e a ativação no GitHub.

## Como funciona

O Python escolhe qual etapa executar e verifica os resultados. Cada papel usa um processo independente de `codex exec` com resposta JSON. As decisões dos modelos podem variar. A ordem das etapas e as condições para avançar ficam nos scripts.

| Etapa | Regra |
| --- | --- |
| Triagem | Uma issue aberta com o rótulo `factory` pode ser aceita, recusada ou devolvida ao autor com perguntas. |
| Especificação | O redator registra escopo e critérios de aceitação. Cada issue aceita ganha uma branch e uma worktree. |
| Implementação | Só o builder recebe `workspace-write`. O script confere os arquivos declarados, faz commit e push em `factory/<id>` e abre um PR em rascunho. |
| Testes | O script executa os comandos do checkout principal na worktree. Se falharem, a rodada termina sem revisores. |
| Revisão | Código sempre. Interface e experiência quando a triagem indica `ui`. Segurança quando indica `security`. Os revisores selecionados rodam em paralelo e todos precisam aprovar. |
| Decisão | O aprovador verifica as evidências. O padrão exige merge humano, mesmo após aprovação técnica. |

Uma rodada reprovada retorna ao builder. Ao esgotar o limite de três rodadas, a fábrica pede intervenção. O padrão é uma issue por vez. A configuração permite processar lotes em paralelo e escolher modelos por função, risco e área. O valor `null` usa o padrão do Codex CLI.

## Comandos após a instalação

| Comando no terminal do projeto | Efeito |
| --- | --- |
| `factory/bin/run` | Exibe apenas o estado local. |
| `factory/bin/run --apply 42` | Executa ou retoma a issue 42 com alterações no GitHub. |
| `factory/bin/run --apply` | Processa a fila elegível em lotes. A consulta do GitHub retorna até 200 issues por vez. |
| `factory/bin/job summary 42` | Exibe o estado da issue 42. |
| `factory/bin/job feedback 42 < feedback.txt` | Reabre uma tarefa em espera humana com as orientações do arquivo e novas rodadas. |
| `python3 -m http.server 8000 --bind 127.0.0.1 --directory factory` | Disponibiliza o [painel local](http://127.0.0.1:8000/dashboard.html). |

Também há uma skill de repositório em `.agents/skills/factory/SKILL.md`. No Codex, uma solicitação como `$factory mostre o estado da issue 42` consulta o estado local. Para iniciar o fluxo com efeitos externos, prefira o terminal. Um Codex aberto dentro de outro pode herdar restrições de rede e escrita.

## Operação e limites

- `--apply` permite comentários, rótulos, push e criação de PR mesmo com o merge manual. Refazer o comando retoma o estágio salvo em `factory/jobs/`. Se a interrupção ocorrer entre uma escrita remota e o registro local, confira o estado remoto antes de repetir, pois um comentário pode ser duplicado. Uma falha de infraestrutura interrompe o job para diagnóstico.
- O GitHub recebe o rascunho antes do teste oficial, como no projeto de origem. O bloqueio dos revisores vale para a fábrica. Proteções de branch e permissões do GitHub continuam importantes. O modo automático opcional sincroniza a base e repete os testes antes de solicitar o merge.
- O script de testes roda como processo local fora da sandbox do Codex. Use um ambiente isolado para projetos confiáveis, sem segredos de produção. As verificações de nomes de arquivos não cobrem todos os tipos de segredo. Os logs, dados das issues e relatórios ficam locais e podem ser sensíveis.
- Cada rodada lê os arquivos anteriores. Não há dependência de sessão persistente, hooks ou histórico do Claude. O painel soma tokens de entrada e saída quando os eventos informam uso. Ele não estima cobrança.
- Os revisores de UI e UX usam evidências disponíveis e pedem correções quando falta validação. Não há navegador embutido. A seleção dos revisores depende da classificação da triagem.
- Os testes locais usam Git real, um origin em disco e substitutos para `gh` e `codex`. Não houve chamada a modelo real nem integração ao vivo com o GitHub durante esses testes.

## Testes e referências

Na pasta extraída, `python3 -B -m unittest discover -s tests -v` executa a suíte offline.

[Codex em modo não interativo](https://developers.openai.com/codex/noninteractive/) · [Skills](https://developers.openai.com/codex/skills/) · [Origem e licença GPLv3](factory/NOTICE.md)
