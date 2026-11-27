#!/usr/bin/env bash
# Build daskgram and publish it.
#
#   ./release.sh                 # build + checks only
#   TWINE_PASSWORD=pypi-... ./release.sh   # build + upload to PyPI
#
# PyPI needs an API token (https://pypi.org/manage/account/token/); the username
# for a token is always __token__.
set -euo pipefail
cd "$(dirname "$0")"

VERSION=$(python -c "import re;print(re.search(r'version = \"([^\"]+)\"', open('pyproject.toml').read()).group(1))")
echo "daskgram $VERSION"

rm -rf dist build src/*.egg-info
python -m build
python -m twine check dist/*

if [[ -n "${TWINE_PASSWORD:-}" ]]; then
  TWINE_USERNAME="${TWINE_USERNAME:-__token__}" python -m twine upload dist/*
  echo "published to PyPI: https://pypi.org/project/daskgram/$VERSION/"
else
  cat <<'TXT'

Собрано, но не отправлено. Чтобы пакет ставился как обычная библиотека
(pip install daskgram без флагов), его нужно один раз опубликовать на PyPI:

  1. Создать токен: https://pypi.org/manage/account/token/
  2. Запустить:     TWINE_PASSWORD=pypi-XXXXXXXX ./release.sh

Для внутреннего индекса (https://daskgram.xyz/pypi/simple/) после сборки:
  scp dist/daskgram-$VERSION-py3-none-any.whl root@31.77.222.90:/var/www/pypi/packages/
  и добавить ссылку в /var/www/pypi/simple/daskgram/index.html
TXT
fi
