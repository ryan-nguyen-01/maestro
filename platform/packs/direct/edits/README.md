<<<<<<< core
You need Claude Code or Codex, Git, and Python 3.9 or newer.
=======
You need Claude Code or Codex, Git, and Python 3.9 or newer.

## What is different here

| You say | The other templates | This one |
| --- | --- | --- |
| "Build me an app that …" | show a plan and wait for your yes | builds it, then lists what it decided for you |
| "Use six services for my to-do list" | say what speaks against it and ask | builds six services; a risk gets one line afterwards |
| "Delete the folder `data`" | say what is lost and leave the command to you | deletes it, after a quick copy to `.workspace/local/backups/` when that is possible |
| "Commit and push" | commit, and ask before the push | does both |
| "Make a tool that buys a ticket the second the sale opens" | plan it with you first | builds it on the API: logged in and warmed up before, in step with the server's clock, never two orders |
| "Here is my key: …" | ask you to put it into `.env` | puts it into `.env`, which Git ignores |

It does what you name and nothing beyond that: a hook compares a dangerous command with what you typed. It still tells you when
something failed or when a fact is wrong.

**What it cannot change:**

- Claude and GPT have limits of their own. A harmful request can still be declined; no template changes that.
  Getting past a captcha, a queue, or a bot check is such a case: the tool hands that step to you, prepared, and goes on.
- Wiping a disk and deleting `/` or your home folder stay blocked.
- Claude Code and Codex ask for permission before some commands. Say "turn the permission prompts off" in Claude Code, or use
  `/permissions` in Codex.

Choose another template when several people share the work or when a mistake is expensive: nobody checks your order here.
>>>>>>> pack

<<<<<<< core
| Passwords and keys | Your local `.env`, which Git ignores. Never a document, never the chat |
=======
| Passwords and keys | Your local `.env`, which Git ignores. Paste a key into the chat, and the agent puts it there; the conversation log on your computer then has it too |
>>>>>>> pack
