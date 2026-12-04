#!/bin/sh
set -eu
cd "$(dirname "$0")"
mkdir -p .models
revision=87416418657359cb625c412a48b6e1d6d41c29bd
scratch=$(mktemp -d .models/.download.XXXXXX)
trap 'rm -rf "$scratch"' EXIT HUP INT TERM

download() {
  name=$1
  expected=$2
  file="$name.traineddata"
  if [ -f ".models/$file" ] && [ "$(git hash-object ".models/$file")" = "$expected" ]; then
    return
  fi
  curl --fail --silent --show-error --location --max-time 60 \
    "https://raw.githubusercontent.com/tesseract-ocr/tessdata_fast/$revision/$file" -o "$scratch/$file"
  if [ "$(git hash-object "$scratch/$file")" != "$expected" ]; then
    printf 'Model verification failed for %s\n' "$file" >&2
    exit 1
  fi
  mv "$scratch/$file" ".models/$file"
  printf 'Verified %s\n' "$file"
}

download eng bbef4675053b5b468cdb477053e28b1c698ba08e
download spa 72e901f13ca52cfe34cf239a368b9ed3c0ddaf26
