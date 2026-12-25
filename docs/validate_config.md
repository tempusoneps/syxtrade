# Validate base strategy
uv run python scripts/validate_config.py -s base

# Validate vnps strategy with verbose output
uv run python scripts/validate_config.py -s vnps -v

# Validate root config (if exists)
uv run python scripts/validate_config.py

# Show help
uv run python scripts/validate_config.py --help
