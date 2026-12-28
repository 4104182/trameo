# Connecter Claude, ChatGPT et d'autres outils d'IA

Les assistants d'IA peuvent chercher, lire et écrire dans vos pages Trameo. Vous ajoutez Trameo à l'assistant une seule fois, par son adresse :

```text
https://<votre serveur>/api/mcp
```

par exemple `https://notes.example.org/api/mcp`. Ce que peut faire un assistant connecté est décrit dans [Outils d'IA (MCP)](api.md#outils-dia-mcp).

Les menus des assistants changent souvent. Les étapes pour Claude Code ont été essayées avec Trameo en décembre 2026 ; celles des autres assistants suivent ce qui était publié à leur sujet à cette date, et peuvent différer de ce que vous voyez.

## Avant de commencer

- _L'assistant doit atteindre votre serveur._ Claude, ChatGPT et Mistral se connectent depuis leurs propres serveurs : le vôtre doit être ouvert à Internet, en HTTPS. Claude n'accepte que le port standard (443). Un serveur qui ne répond que sur votre réseau domestique fonctionne avec les outils qui tournent sur votre ordinateur, comme Claude Code.
- _Un administrateur doit autoriser les applications connectées_ : elles sont désactivées par défaut. Dans **Administration** › **Applications connectées**, choisissez qui peut se connecter (voir [Applications connectées](administration.md#applications-connectées)). Un choix simple est **Chaque application, une fois approuvée par un administrateur** : vous essayez de vous connecter, cliquez sur **Approuver** à côté de la nouvelle application, puis réessayez.

Avec **Les applications qui redirigent vers les hôtes ci-dessous**, indiquez les hôtes des assistants que vous utilisez :

| Assistant                    | Hôtes                     |
| ---------------------------- | ------------------------- |
| Claude (web, bureau, mobile) | `claude.ai`               |
| ChatGPT                      | `chatgpt.com`             |
| Claude Code, Gemini CLI      | `localhost`               |
| VS Code                      | `127.0.0.1`, `vscode.dev` |

Pour un autre assistant, choisissez d'abord l'approbation : son hôte s'affiche dans **Applications inscrites** une fois qu'il a essayé de se connecter.

## Claude

Les connecteurs fonctionnent avec toutes les formules ; la formule gratuite a droit à un connecteur personnalisé. Ajoutez Trameo dans un navigateur web : il est ensuite disponible dans les applications de bureau et mobiles du même compte.

1. Ouvrez [claude.ai/customize/connectors](https://claude.ai/customize/connectors).
2. Cliquez sur « + Add », puis sur « Add custom connector ».
3. Saisissez l'adresse de votre serveur, qui se termine par `/api/mcp`, et cliquez sur « Continue ».
4. Comme méthode de connexion, choisissez « OAuth », puis « Automatic registration (DCR) ». Ne choisissez ni « Claude's OAuth client (CIMD) », ni « Your own OAuth client » : Trameo n'a pas de client à vous donner.
5. Cliquez sur « Add », puis connectez-vous : Trameo s'ouvre. Continuez avec [Donner l'accès](#donner-laccès).
6. Dans une conversation, cliquez sur « + » sous le message, puis sur « Connectors », et activez Trameo.

Avec une formule Team ou Enterprise, un propriétaire ajoute d'abord le connecteur dans « Organization settings », « Connectors » : « Add », « Custom », « Web », puis les mêmes étapes. Chaque membre ouvre ensuite la page de l'étape 1 et clique sur « Connect » à côté de Trameo.

## ChatGPT

Les formules qui acceptent un connecteur personnalisé, et le droit d'écrire, dépendent d'OpenAI et changent souvent : consultez l'aide de ChatGPT pour la vôtre. Dans un navigateur web :

1. Ouvrez les réglages de ChatGPT, puis la section des applications, aussi appelées connecteurs ou plugins.
2. Si rien ne permet d'ajouter un serveur MCP personnalisé, activez le mode développeur (« Developer mode ») dans les réglages avancés de cette section. Dans l'espace d'une entreprise, un administrateur doit parfois l'autoriser.
3. Ajoutez un serveur personnalisé : donnez-lui un nom, par exemple « Trameo », et l'adresse de votre serveur, qui se termine par `/api/mcp`.
4. Comme authentification, choisissez « OAuth ». Laissez vides l'identifiant et le secret du client : ChatGPT s'inscrit de lui-même.
5. Validez : Trameo s'ouvre. Continuez avec [Donner l'accès](#donner-laccès).
6. Dans une nouvelle conversation, choisissez Trameo dans le menu « + ».

ChatGPT peut vous demander de confirmer avant de modifier une page.

## Claude Code

1. Dans un terminal, ajoutez Trameo :

   ```bash
   claude mcp add --transport http --scope user trameo https://notes.example.org/api/mcp
   ```

   `--scope user` le rend disponible dans tous vos projets. Sans cette option, il n'est ajouté qu'au projet en cours.

2. Connectez-vous :

   ```bash
   claude mcp login trameo
   ```

   Votre navigateur ouvre Trameo. Continuez avec [Donner l'accès](#donner-laccès).

3. Vérifiez la connexion : `claude mcp list` affiche `Connected` à côté de Trameo.

Sur une machine sans navigateur, lancez `claude mcp login trameo --no-browser` : ouvrez sur votre ordinateur l'adresse affichée, puis collez l'adresse vers laquelle vous êtes renvoyé. Vous pouvez aussi utiliser un [jeton d'API](#tout-autre-outil).

## Autres assistants

- _VS Code avec GitHub Copilot_ : ouvrez la palette de commandes, lancez « MCP: Add Server », choisissez le type HTTP, puis saisissez l'adresse. VS Code ouvre Trameo à la première connexion.
- _Mistral Le Chat_ : sur la page « Connectors », ajoutez un connecteur, ouvrez l'onglet « Custom MCP Connector », puis saisissez l'adresse. Dans une organisation, seul un administrateur peut le faire.
- _Gemini CLI_ : ajoutez le serveur à `~/.gemini/settings.json`, puis tapez `/mcp auth trameo` dans Gemini CLI :

  ```json
  {
    "mcpServers": {
      "trameo": { "httpUrl": "https://notes.example.org/api/mcp" }
    }
  }
  ```

- _Cursor_ : utilisez un [jeton d'API](#tout-autre-outil), dans `~/.cursor/mcp.json`.

## Tout autre outil

Un outil compatible avec les serveurs MCP distants en HTTP (Streamable HTTP) a besoin :

- de l'adresse `https://<votre serveur>/api/mcp` ;
- pour se connecter, d'OAuth avec inscription automatique du client. Si un identifiant ou un secret de client est demandé, laissez-les vides.

Un outil sans OAuth utilise à la place un [jeton d'API](getting-started.md#jetons-dapi). Créez-en un avec l'accès et les espaces voulus, puis donnez-le dans un en-tête `Authorization`. La plupart des outils ont un fichier de réglages comme celui-ci :

```json
{
  "mcpServers": {
    "trameo": {
      "type": "http",
      "url": "https://notes.example.org/api/mcp",
      "headers": { "Authorization": "Bearer trm_…" }
    }
  }
}
```

Avec Claude Code :

```bash
claude mcp add --transport http --scope user trameo https://notes.example.org/api/mcp --header "Authorization: Bearer $TOKEN"
```

Qui possède le jeton possède son accès : ne le mettez pas dans un fichier que vous partagez. Un jeton d'API ne dépend pas des **Applications connectées**.

## Donner l'accès

Trameo ouvre la page **Connecter une application** :

![La page de consentement d'un connecteur](images/oauth-consent.png)

1. Connectez-vous si besoin.
2. Vérifiez le nom de l'application et l'adresse vers laquelle vous serez renvoyé. N'autorisez qu'une application que vous êtes en train de configurer vous-même.
3. Choisissez l'accès : **Lecture seule**, ou **Lecture et écriture** pour laisser l'assistant créer et modifier des pages.
4. Choisissez les espaces : **Tous mes espaces, y compris les futurs**, ou **Seulement ces espaces :** et ceux à ouvrir.
5. Cliquez sur **Autoriser**. Vous revenez dans l'assistant.

L'assistant agit avec vos droits, dans les espaces choisis. Ses modifications apparaissent dans l'[historique](history.md) des pages comme les vôtres. Il ne lit ni les pages tenues à l'écart de l'IA, ni les espaces où l'IA est désactivée (voir [Tenir des dossiers et des pages à l'écart de l'IA](ai-assistant.md#tenir-des-dossiers-et-des-pages-à-lécart-de-lia)).

## Vérifier que cela fonctionne

Demandez à l'assistant, dans une nouvelle conversation :

> Liste mes espaces Trameo.

Puis, avec **Lecture et écriture** :

> Dans Trameo, crée une page nommée « Test de connexion » dans mon espace personnel, avec une phrase.

La page apparaît dans la barre latérale de Trameo. Vous pouvez la supprimer.

## Retirer l'accès

- _Dans Trameo_, dans **Mon compte** › **Jetons d'API**, révoquez l'**Application connectée**, ou le jeton que vous avez donné. L'assistant ne peut plus ni lire ni écrire. Un administrateur peut aussi oublier l'application pour tout le monde dans **Administration** › **Applications connectées**.
- _Dans l'assistant_, retirez le connecteur : dans Claude, sur la page des connecteurs, dans le menu « ⋮ » du connecteur, « Remove » ; dans Claude Code, `claude mcp logout trameo`, puis `claude mcp remove trameo` ; ailleurs, dans les réglages où vous l'avez ajouté.

Une connexion inutilisée pendant 30 jours prend fin d'elle-même : connectez-vous à nouveau.

## Résoudre un problème

| Ce que vous voyez                                                         | Que faire                                                                                                                                                                                                                                   |
| ------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| L'assistant n'atteint pas le serveur                                      | Ouvrez l'adresse de Trameo depuis un téléphone hors de votre réseau, sans Wi-Fi : elle doit répondre en HTTPS. Vérifiez que l'adresse du connecteur se termine par `/api/mcp`.                                                              |
| L'assistant ne trouve pas comment se connecter, ou ne peut pas s'inscrire | Les applications connectées sont désactivées, ou l'hôte de l'assistant n'est pas indiqué : voir [Avant de commencer](#avant-de-commencer). L'administrateur voit aussi un avertissement quand `TRAMEO_PUBLIC_URL` n'est pas réglé.          |
| L'application affiche **En attente d'approbation**                        | Un administrateur clique sur **Approuver** dans **Administration** › **Applications connectées**. Connectez-vous ensuite à nouveau.                                                                                                         |
| Vous vous êtes connecté trop tard                                         | Une application qui n'a pas été autorisée dans la journée est oubliée : retirez le connecteur et ajoutez-le à nouveau.                                                                                                                      |
| L'assistant lit mais ne peut pas écrire                                   | Il a l'accès **Lecture seule** : retirez-le, puis connectez-vous à nouveau avec **Lecture et écriture**. Avec ChatGPT, votre formule ne permet peut-être pas d'écrire. Votre rôle dans l'espace doit aussi permettre de modifier les pages. |
| Une page ou un espace manque                                              | L'espace n'a pas été choisi, ou la page n'est pas ouverte à **Tous les modèles** : voir [Tenir des dossiers et des pages à l'écart de l'IA](ai-assistant.md#tenir-des-dossiers-et-des-pages-à-lécart-de-lia).                               |
