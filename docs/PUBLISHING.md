# Publikacja na GitHub

Repozytorium jest przygotowane lokalnie (historia commitów, tagi, CI, szablony
zgłoszeń). Wystarczy wskazać zdalne repozytorium.

## 1. Sprawdź stan

```bash
git status
git log --oneline --decorate
git tag
```

## 2. Utwórz repozytorium

```bash
gh repo create dareu-ek87-linux --public --source=. --remote=origin --push
```

Bez `gh`:

```bash
git remote add origin git@github.com:<TWOJ_USER>/dareu-ek87-linux.git
git push -u origin main
git push origin --tags
```

## 3. Po wrzuceniu

- w `pyproject.toml` podmień `ueer` i adresy `github.com/ueer/...` na własne,
- w `install.sh` nic nie trzeba zmieniać,
- dodaj zrzuty ekranu do `docs/` i podlinkuj w README (opcjonalnie),
- włącz GitHub Actions (CI startuje automatycznie),
- dodaj temat repozytorium: `dareu`, `ek87`, `rgb`, `linux`, `hidraw`.

## 4. Wydanie

```bash
git tag -a v1.1.0 -m "v1.1.0"
git push origin v1.1.0
```

Workflow `release.yml` zbuduje `sdist` i wheel i dołączy je do wydania.
