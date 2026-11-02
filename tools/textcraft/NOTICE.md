# TextCraft (third-party code)

`agentenv_textcraft/` is TextCraft as packaged by AgentGym (https://github.com/WooooDyy/AgentGym,
`agentenv-textcraft/agentenv_textcraft`), MIT License, Copyright (c) 2023 FudanNLP-Agent (see LICENSE in this
directory). TextCraft was introduced by ADaPT (Prasad et al., 2024; https://github.com/archiki/ADaPT, MIT License).

Changes in this copy: `crafting_tree.py`, `environment.py` and `utils.py` are byte-identical to AgentGym's; in
`__init__.py` the imports of AgentGym's web server (`server`, `launch`) are removed, so the environment runs in-process
without FastAPI. `README.md` is AgentGym's.

**Not included: the crafting recipes** (`agentenv_textcraft/recipes/*.json`, 860 files). They are Minecraft 1.16.5
recipe data taken from https://github.com/InventivetalentDev/minecraft-assets, whose license we could not establish,
so we do not redistribute them. Install them with:

    git clone --depth 1 https://github.com/WooooDyy/AgentGym.git /tmp/AgentGym
    cp -r /tmp/AgentGym/agentenv-textcraft/agentenv_textcraft/recipes tools/textcraft/agentenv_textcraft/

The runs in the paper used exactly these 860 files.
