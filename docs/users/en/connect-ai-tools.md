# Connecting Claude, ChatGPT and other AI tools

AI assistants can search, read and write your Trameo pages. You add Trameo to the assistant once, by its address:

```text
https://<your server>/api/mcp
```

for example `https://notes.example.org/api/mcp`. What a connected assistant can do is described in [AI tools (MCP)](api.md#ai-tools-mcp).

The menus of the assistants change often. The steps for Claude Code were tried with Trameo in December 2026; those of the other assistants follow what was published about them at that date, and may differ from what you see.

## Before you start

- _The assistant must reach your server._ Claude, ChatGPT and Mistral connect from their own servers: yours must be open to the Internet, over HTTPS. Claude only accepts the standard port (443). A server that only answers on your home network works with tools that run on your computer, such as Claude Code.
- _An administrator must allow connected applications_: they are off by default. In **Administration** › **Connected applications**, choose who may connect (see [Connected applications](administration.md#connected-applications)). A simple choice is **Each application, once approved by an administrator**: you try to connect, click **Approve** next to the new application, then try again.

With **Applications that redirect to the hosts below**, list the hosts of the assistants you use:

| Assistant                     | Hosts                     |
| ----------------------------- | ------------------------- |
| Claude (web, desktop, mobile) | `claude.ai`               |
| ChatGPT                       | `chatgpt.com`             |
| Claude Code, Gemini CLI       | `localhost`               |
| VS Code                       | `127.0.0.1`, `vscode.dev` |

For another assistant, choose approval first: its host is shown in **Registered applications** once it has tried to connect.

## Claude

Connectors work with every plan; the free plan has one custom connector. Add Trameo in a web browser: it is then available in the desktop and mobile applications of the same account.

1. Open [claude.ai/customize/connectors](https://claude.ai/customize/connectors).
2. Click “+ Add”, then “Add custom connector”.
3. Enter the address of your server, ending in `/api/mcp`, and click “Continue”.
4. As the sign-in method, choose “OAuth”, then “Automatic registration (DCR)”. Do not choose “Claude's OAuth client (CIMD)” nor “Your own OAuth client”: Trameo has no client to give you.
5. Click “Add”, then connect: Trameo opens. Continue with [Giving access](#giving-access).
6. In a conversation, click “+” below the message, then “Connectors”, and turn Trameo on.

With a Team or Enterprise plan, an owner first adds the connector in “Organization settings”, “Connectors”: “Add”, “Custom”, “Web”, then the same steps. Each member then opens the page of step 1 and clicks “Connect” next to Trameo.

## ChatGPT

Which plans accept a custom connector, and whether it may write, depends on OpenAI and changes often: look at the help of ChatGPT for yours. In a web browser:

1. Open the settings of ChatGPT, then the section for apps, also named connectors or plugins.
2. If nothing lets you add a custom MCP server, turn on “Developer mode” in the advanced settings of this section. In a company workspace, an administrator may have to allow it.
3. Add a custom server: give it a name, for example “Trameo”, and the address of your server, ending in `/api/mcp`.
4. As the authentication, choose “OAuth”. Leave the client identifier and secret empty: ChatGPT registers by itself.
5. Confirm: Trameo opens. Continue with [Giving access](#giving-access).
6. In a new conversation, choose Trameo in the “+” menu.

ChatGPT may ask you to confirm before it changes a page.

## Claude Code

1. In a terminal, add Trameo:

   ```bash
   claude mcp add --transport http --scope user trameo https://notes.example.org/api/mcp
   ```

   `--scope user` makes it available in all your projects. Without it, it is added to the current one only.

2. Sign in:

   ```bash
   claude mcp login trameo
   ```

   Your browser opens Trameo. Continue with [Giving access](#giving-access).

3. Check the connection: `claude mcp list` shows `Connected` next to Trameo.

On a machine without a browser, run `claude mcp login trameo --no-browser`: open the address it prints on your computer, then paste the address you are sent back to. You can also use an [API token](#any-other-tool).

## Other assistants

- _VS Code with GitHub Copilot_: open the command palette, run “MCP: Add Server”, choose the HTTP type, then enter the address. VS Code opens Trameo at the first connection.
- _Mistral Le Chat_: on the “Connectors” page, add a connector, open the “Custom MCP Connector” tab, then enter the address. In an organization, only an administrator can do it.
- _Gemini CLI_: add the server to `~/.gemini/settings.json`, then type `/mcp auth trameo` in Gemini CLI:

  ```json
  {
    "mcpServers": {
      "trameo": { "httpUrl": "https://notes.example.org/api/mcp" }
    }
  }
  ```

- _Cursor_: use an [API token](#any-other-tool), in `~/.cursor/mcp.json`.

## Any other tool

A tool that supports remote MCP servers over HTTP (Streamable HTTP) needs:

- the address `https://<your server>/api/mcp`;
- to sign in, OAuth with automatic registration of the client. If a client identifier or secret is asked, leave them empty.

A tool without OAuth takes an [API token](getting-started.md#api-tokens) instead. Create one with the access and the workspaces you want, then give it in an `Authorization` header. Most tools have a settings file like this one:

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

With Claude Code:

```bash
claude mcp add --transport http --scope user trameo https://notes.example.org/api/mcp --header "Authorization: Bearer $TOKEN"
```

Whoever has the token has its access: do not put it in a file that you share. An API token does not depend on **Connected applications**.

## Giving access

Trameo opens the page **Connect an application**:

![The consent page of a connector](images/oauth-consent.png)

1. Sign in if needed.
2. Check the name of the application and the address you go back to. Allow only an application you are setting up yourself.
3. Choose the access: **Read only**, or **Read and write** to let the assistant create and change pages.
4. Choose the workspaces: **All my workspaces, including future ones**, or **Only these workspaces:** and those to open.
5. Click **Allow**. You are back in the assistant.

The assistant acts with your rights, in the workspaces you chose. Its changes show in the [history](history.md) of the pages as yours. It reads neither the pages kept away from AI, nor the workspaces where AI is turned off (see [Keeping folders and pages away from AI](ai-assistant.md#keeping-folders-and-pages-away-from-ai)).

## Checking that it works

Ask the assistant, in a new conversation:

> List my Trameo workspaces.

Then, with **Read and write**:

> In Trameo, create a page named “Connection test” in my personal workspace, with one sentence in it.

The page appears in the sidebar of Trameo. You can delete it.

## Removing the access

- _In Trameo_, in **My account** › **API tokens**, revoke the **Connected application**, or the token you gave. The assistant can no longer read or write. An administrator can also forget the application for everyone in **Administration** › **Connected applications**.
- _In the assistant_, remove the connector: in Claude, on the connectors page, in the “⋮” menu of the connector, “Remove”; in Claude Code, `claude mcp logout trameo`, then `claude mcp remove trameo`; elsewhere, in the settings where you added it.

A connection unused for 30 days ends by itself: connect again.

## Troubleshooting

| What you see                                              | What to do                                                                                                                                                                                               |
| --------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| The assistant cannot reach the server                     | Open the address of Trameo from a phone outside your network, without Wi-Fi: it must answer over HTTPS. Check that the address of the connector ends in `/api/mcp`.                                      |
| The assistant finds no way to sign in, or cannot register | Connected applications are turned off, or the host of the assistant is not listed: see [Before you start](#before-you-start). The administrator also sees a warning when `TRAMEO_PUBLIC_URL` is not set. |
| The application shows **Waiting for approval**            | An administrator clicks **Approve** in **Administration** › **Connected applications**. Then connect again.                                                                                              |
| You connected too late                                    | An application that was not authorized within a day is forgotten: remove the connector and add it again.                                                                                                 |
| The assistant reads but cannot write                      | It has the **Read only** access: remove it, then connect again with **Read and write**. With ChatGPT, your plan may not allow writing. Your own role in the workspace must also allow changing pages.    |
| A page or a workspace is missing                          | The workspace was not chosen, or the page is not open to **All models**: see [Keeping folders and pages away from AI](ai-assistant.md#keeping-folders-and-pages-away-from-ai).                           |
