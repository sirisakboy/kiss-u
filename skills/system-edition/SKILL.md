# System Edition Skill

This skill helps you manage your shared environment configuration (`~/.env_shared`) which is used by both Bash and Zsh.

## How to use

To add a new environment variable or path, use the following commands:

### Add a new path
`echo 'export PATH="$HOME/new/path:$PATH"' >> ~/.env_shared`

### Add a new environment variable
`echo 'export MY_VAR="value"' >> ~/.env_shared`

### Add a new alias
`echo "alias myalias='command'" >> ~/.env_shared`

After updating, either restart your terminal or run:
`source ~/.env_shared`
