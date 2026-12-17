"""Ticket branch configuration and the instruction for editing product files."""

BRANCH_RULE = '製品のファイルは `./ticket.sh start` で作ったブランチでだけ変える。ベースのブランチ（例: main）で変えて commit してよいのは、`tickets/` の下、合意の前の `product-brief.md`、PDH の設定（`.pdh-config.json`）、PDH の導入・更新の作業で変えるファイル、git が無視するファイル（例: `./tmp/` の下）だけ。git で自分でブランチを作らない。'


def branch_fields(lines, *keys):
    # ticket.sh reads the first value of these top-level scalars, removing comments and quotes.
    fields = {}
    for line in lines:
        key, _, value = line.split("#", 1)[0].partition(":")
        if key in keys and key not in fields:
            value = value.strip()
            if value.startswith(('"', "'")):
                quote, value = value[0], value[1:]
                if quote in value:
                    value = value.rsplit(quote, 1)[0]
            if value:
                fields[key] = value
    return fields


def ticket_config(root):
    return next((root / name for name in (".ticket-config.yaml", ".ticket-config.yml")
                 if (root / name).is_file()), None)


def default_branch(root):
    config = ticket_config(root)
    if config is None:
        return "main"
    return branch_fields(config.read_text(encoding="utf-8").splitlines(), "default_branch").get("default_branch", "main")
