#!/bin/bash
#
# Broker SDK is now managed via pyproject.toml (vnbrokers)
# git submodule add git@github.com:zuongthaotn/stock-price-patterns.git lib/stock_price_patterns
git pull --recurse-submodules
#
git submodule update --init --recursive
#
git submodule update --recursive --remote
