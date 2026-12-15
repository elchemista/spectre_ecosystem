# Spectre Ecosystem

## Revisione del recupero delle operazioni

Per provare il percorso completo usa le revisioni di
[ecosystem.json](ecosystem.json) e [governed.json](governed.json).
Il comando seguente scarica i sei repository necessari in una cartella
temporanea e verifica ogni SHA prima di compilare.

```sh
python3 scripts/governed.py --profile /tmp/spectre-profile
```

Servono Python 3, Git, Elixir 1.19, OTP 28, Hex, Rebar e gli eseguibili
PostgreSQL nel PATH. Avvia il test come utente normale. Il profilo usa un
cluster temporaneo. Aggiungi `--lean` con Lake e la toolchain indicata in
`gam/lean/lean-toolchain` per eseguire anche i vettori del kernel formale.
Con `--local` lo script verifica i commit delle copie affiancate già presenti.

| Percorso da leggere | Cosa verificare |
| --- | --- |
| [Rimborso YAT](https://github.com/elchemista/spectre_gip/blob/db4f5aa69191efddae6e296779fa85307052c248/test/refund_recovery_test.exs) | Il consenso mostra 6.000 centesimi. La ricevuta del servizio precede la conferma del fornitore simulato. |
| [Budget condiviso](https://github.com/elchemista/spectre/blob/a028dcdd5ff5d5b3cc94a65fdb35ea91642040fa/test/server/managed_limits_test.exs) | Due Activity competono per le ultime unità residue. La ripartenza conserva la spesa incerta. |
| [Recupero e revisione](https://github.com/elchemista/spectre_gip/blob/db4f5aa69191efddae6e296779fa85307052c248/test/integration_test.exs) | Dopo il riavvio il gestore recupera la ricevuta e un revisore distinto decide la chiusura del Duty. |
| [Confronto con GAM](https://github.com/elchemista/ex_gam/blob/52fdd1035c094100f042d1935d1113a7d70ba84c/test/gam/core/formal_vectors_test.exs) | Il runtime OTP verifica i casi di esaurimento del budget e revoca dopo un tentativo incerto. |

Un risultato positivo di `reconcile/2` per `gip_submit` dimostra la consegna.
Per considerare concluso un rimborso serve anche il risultato del servizio
remoto. Il test copre una simulazione con journal SQLite e non muove denaro.

`spectre_ecosystem` controlla ogni giorno che le librerie Spectre pubbliche
compilino e passino i test insieme al core richiesto. Il risultato viene
pubblicato come pagina HTML e come JSON utilizzabile da qualsiasi sito.

Non servono GitHub App, PAT o secret: il workflow clona repository pubblici e
usa soltanto `contents: read`.

La generazione giornaliera non interroga la GitHub API: SHA e versioni GitHub
arrivano direttamente dai checkout e dagli artifact prodotti dalla matrice.

## Compatibilità con Spectre 0.5

Il catalogo [ecosystem.json](ecosystem.json) fissa il core e nove librerie
a commit Git completi. Il test di integrazione esegue il flusso sia nel
server principale sia in una Activity. Usa la stessa revisione del core
selezionata dal catalogo. Il test di recupero delle ricevute aggiunge
ExGAM, ExGIP e SpectreGIP con le revisioni in [governed.json](governed.json).

`spectre_ref` permette ancora di scegliere un branch, tag o SHA diverso per il
core. I satelliti mantengono i pin del catalogo: cambiare solo il core non
seleziona automaticamente nuove versioni delle altre librerie. Per verificare
un altro insieme, aggiorna esplicitamente i relativi `default_ref`.

Il report conserva gli SHA realmente testati in `check.dependency_sources`.
Un branch segue nuovi commit; uno SHA identifica la stessa revisione nei run
successivi. Il solo orchestratore rimane su `main`: non fissa se stesso nel
catalogo che deve aggiornare.

Il [demo](https://github.com/elchemista/demo_spectre) usa invece un proprio
manifest di pin Git per riprodurre l'applicazione completa con PostgreSQL.

## Come funziona

Il workflow [`.github/workflows/compatibility.yml`](.github/workflows/compatibility.yml):

1. legge i repository da [`ecosystem.json`](ecosystem.json);
2. clona `spectre`, ogni libreria pubblica e le sue dipendenze transitive;
3. imposta `SPECTRE_PATH` e gli override dei satelliti sui checkout compatibili;
4. esegue `mix deps.get`, compilazione warning-free e test;
5. legge le versioni da `mix.exs` e da Hex;
6. pubblica `index.html` e `status.json` con GitHub Pages.

![Spectre Ecosystem: Come funziona](docs/assets/readme-architecture.svg)

[Diagram source](docs/assets/readme-architecture.mmd).

I job sono indipendenti: una libreria fallita rende rosso il proprio job, ma il
report viene comunque pubblicato e mostra il fallimento.

## Repository

Il registry contiene il core `spectre` e nove librerie:

- `spectre_beam`
- `spectre_directive`
- `spectre_kinetic`
- `spectre_lab`
- `spectre_ledger`
- `spectre_lens`
- `spectre_mnemonic`
- `spectre_prism`
- `spectre_pulse`

## Integrazione completa dello Stack

Il progetto [`integration/stack_tools`](integration/stack_tools/README.md) verifica
un unico workflow AgentServer/GAM con tutte e nove le librerie: lettura,
preparazione di proposte, consenso, esecuzione, checkpoint e recovery.
I servizi esterni sono fixture deterministiche; gli adapter dei package e il
confine GAM sono reali.

Il job **Nine-package AgentServer integration** della CI ecosystem seleziona core
e satelliti dagli SHA di `ecosystem.json`. Questa verifica vive nell'ecosistema;
la CI del core resta indipendente dai checkout delle librerie.

Con il core e i nove pacchetti affiancati a questo repository, esegui

```bash
cd integration/stack_tools
export SPECTRE_PATH="$(cd ../../../spectre && pwd)"
elixir ../../scripts/locked_deps.exs
mix compile --warnings-as-errors
mix test --max-cases 4
```

Lo script esclude da una copia temporanea di `mix.lock` solo i pacchetti
caricati da percorsi locali. Così `--check-locked` continua a verificare le
versioni delle loro dipendenze anche dopo una nuova pubblicazione su Hex.

## Feed pubblico

Dopo aver selezionato **GitHub Actions** in **Settings > Pages > Build and
deployment**, gli endpoint sono:

```text
https://elchemista.github.io/spectre_ecosystem/
https://elchemista.github.io/spectre_ecosystem/status.json
```

Ogni libreria espone sempre:

- `status`: risultato del controllo centrale;
- `hex_version`: ultima versione Hex stabile, oppure `null`;
- `github_version`: versione dichiarata dal checkout GitHub;
- `version`: versione Hex quando esiste, altrimenti quella GitHub;
- `check.run_url`: link al run che ha prodotto il risultato;
- `check.dependency_sources`: riferimenti e SHA delle dipendenze satellite testate.

Il campo `generated_at` permette al sito consumatore di rilevare dati vecchi.

## Esecuzione manuale

Da **Actions > Check and publish ecosystem > Run workflow** puoi scegliere:

- `spectre_ref`: branch, tag o SHA del core; il modulo mostra il default corrente;
- `profile`: `compat` esegue i test, `full` aggiunge la coverage;
- `packages`: `all` oppure una lista separata da virgole.

Il workflow parte anche ogni giorno alle 04:37 UTC e ai push rilevanti su
`main`.

## CLI locale

Il progetto non ha dipendenze esterne e richiede Erlang/OTP 28+ ed Elixir
1.19+.

```bash
MIX_ENV=prod mix escript.build
./spectre-ecosystem validate
./spectre-ecosystem list
./spectre-ecosystem plan --spectre-ref 0.5.0 --include-core --format github-matrix
```

L'esempio usa il tag della release 0.5.0. Sostituiscilo con un branch, tag o altro
SHA per una campagna esplicita; i pin dei satelliti restano quelli del catalogo.

Per generare il feed da risultati già raccolti:

```bash
./spectre-ecosystem snapshot \
  --results-dir compatibility-results \
  --output status.json
```

## Aggiungere una libreria

La libreria deve essere pubblica, essere registrata in `ecosystem.json` e usare
il checkout indicato da `SPECTRE_PATH` quando la variabile è presente. Non deve
avere un workflow speciale. Vedi [docs/ADDING_A_PACKAGE.md](docs/ADDING_A_PACKAGE.md).

## Gate locali

```bash
mix format --check-formatted
mix compile --warnings-as-errors
mix test --cover
python3 -m unittest discover -s test -p '*_test.py'
mix escript.build
./spectre-ecosystem validate
```

Licenza Apache-2.0: [LICENSE](LICENSE).
