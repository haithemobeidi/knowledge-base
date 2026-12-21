---
stack: [tauri, rust, macros]
kind: gotcha
last_verified: 2026-12-21
---

# A `#[tauri::command]` cannot be registered through a `pub use` re-export

**One-liner:** `tauri::generate_handler![module::my_command]` fails with "could not find `__cmd__my_command` in `module`" when `my_command` is defined in a submodule and only re-exported with `pub use`. The attribute macro generates a hidden helper item beside the function, in the defining module, and `generate_handler!` looks for it at the path you give. Register the command by its defining path (`module::submodule::my_command`) and make that submodule `pub`.

*LLM Hub, 2026-12-21 (Tauri 2): a `connect_chrome_link` command lived in `browser_link/install.rs`, re-exported from `browser_link/mod.rs` with `pub use install::connect_chrome_link;`. The re-export also drew an "unused import" warning, which was the clue that nothing read it.*

## Fix

```rust
// browser_link/mod.rs
pub mod install;               // not `mod install;` + `pub use install::connect_chrome_link;`

// lib.rs
.invoke_handler(tauri::generate_handler![
    commands::browser_link::install::connect_chrome_link,
])
```

Related: [tauri-ipc-serde.md](./tauri-ipc-serde.md) (the other half of declaring commands right).
