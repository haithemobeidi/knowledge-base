---
stack: [llm, local-models, llama-cpp, linux, amd, tauri]
kind: technique
last_verified: 2026-12-25
---

# llama-server's router as a desktop app's engine: several models on one address, and three defaults to change

**One-liner:** `llama-server --models-preset models.ini --models-max 1` serves several models on one address and swaps them by the name in the request, so an app needs no model manager of its own. As an app's background engine it needs three more things: `--cors-origins localhost` (or web pages can use it), a parent-death signal (or it outlives the app with the model still in memory), and an explicit load call when the user picks a model.

*LLM Hub, llama.cpp builds 13368 and b13712, Vulkan on AMD Strix Halo (128 GB unified), 2026-12-25.*

- **One settings file.** `[*]` holds what all models share (context size, GPU layers, `jinja`), one section per model. The section's name is the model's name in every request, and must match the app's list and the agent's settings letter for letter.
- **Browser pages.** Listening on `127.0.0.1` does not keep out a web page open in the user's own browser. Restrict the allowed origins.
- **Closing the app left the server running**, with tens of gigabytes held. In the start script: `exec setpriv --pdeathsig TERM llama-server ...`. `exec` matters too, so the process the app stops IS the server.
- **Loading ahead:** `POST /models/load` with the model's name. With `--models-max 1`, unload the other model first, and treat "model is already running" as success. Picking a model then costs the user 6 to 11 s at a moment they expect it, instead of at their first message.
- **A guessing helper (speculative decoding) is worth measuring per draft length.** With Qwen's own MTP helper on a 35B mixture-of-experts model: code went from 50 to 84 tokens a second, prose from 49 to 57. Three drafts beat four. The big model checks every guess, so the helper changes speed, not which model answers.
- **A bigger window can be cheap.** Going from 131K to 262K was estimated at about 3 GB for the 35B and just over 1 GB for a 95B. Work it out for the model at hand before assuming it does not fit. Not measured with a full window.
- **New model families need new builds.** Unpack a newer llama.cpp beside the start script and prefer it there, instead of waiting for the distro's package.

Related: [host-a-coding-agent-in-your-app-over-acp.md](./host-a-coding-agent-in-your-app-over-acp.md) (the same idea on Basalt's router), [compare-local-agent-models-with-the-tasks-lessons-held-out.md](./compare-local-agent-models-with-the-tasks-lessons-held-out.md) (which model to pick).
