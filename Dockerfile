# syntax=docker/dockerfile:1.7
# ============================================================================================================
# FICHIER FABRIQUÉ par tools/dockerfile.py depuis applis.yaml : ne pas le modifier à la main.
# ============================================================================================================

# ---------- Interface du Bac à sable ----------
FROM node:22-bookworm-slim AS interface
WORKDIR /build
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY frontend/ ./
RUN mkdir -p /app && npx vite build --outDir /app/static --emptyOutDir

# ---------- Dépendances du Bac à sable ----------
FROM python:3.12-slim-bookworm AS roues
WORKDIR /build
COPY requirements.txt .
RUN pip wheel --no-cache-dir --wheel-dir /wheels -r requirements.txt

# ---------- Outils communs des lanceurs de démonstration (ils importent des modules de tests) ----------
FROM python:3.12-slim-bookworm AS commun
RUN pip install --no-cache-dir --target /commun pytest==8.4.2

# ---------- pandoc 3.1.3 pour Kit d'urgence (paquet amd64 du projet pandoc, comme son image) ----------
FROM python:3.12-slim-bookworm AS pandoc
ADD https://github.com/jgm/pandoc/releases/download/3.1.3/pandoc-3.1.3-1-amd64.deb /pandoc.deb

# ---------- L'Anneau 0.22.6 (anneau @ 99029fe) ----------
FROM python:3.12-slim-bookworm AS py-anneau
RUN apt-get update && apt-get install -y --no-install-recommends gcc libffi-dev && rm -rf /var/lib/apt/lists/*
ADD --keep-git-dir=false https://github.com/baloodusudouest/anneau.git#99029fe5f71106a939b1701d007ea5e0b6462660 /src
RUN pip install --no-cache-dir --target /site -r /src/requirements.txt && rm -rf /src/.github
FROM node:22-bookworm-slim AS ui-anneau
COPY --from=py-anneau /src /build
WORKDIR /build/frontend
RUN npm ci --no-audit --no-fund && npx vite build --outDir /out --emptyOutDir

# ---------- carnet 3.12.0 (carnet @ 9425a63) ----------
FROM python:3.12-slim-bookworm AS py-carnet
RUN apt-get update && apt-get install -y --no-install-recommends gcc libffi-dev && rm -rf /var/lib/apt/lists/*
ADD --keep-git-dir=false https://github.com/baloodusudouest/carnet.git#9425a631519923470d211e3db286a34940783c9f /src
RUN pip install --no-cache-dir --target /site -r /src/requirements.txt && rm -rf /src/.github
FROM node:22-bookworm-slim AS ui-carnet
COPY --from=py-carnet /src /build
WORKDIR /build/frontend
RUN npm ci --no-audit --no-fund && npx vite build --outDir /out --emptyOutDir

# ---------- Chambre noire 0.11.2 (chambre-noire @ 2f30b3b) ----------
FROM python:3.12-slim-bookworm AS py-chambre-noire
RUN apt-get update && apt-get install -y --no-install-recommends gcc libffi-dev && rm -rf /var/lib/apt/lists/*
ADD --keep-git-dir=false https://github.com/baloodusudouest/chambre-noire.git#2f30b3b971514830338dbda2159cf08756d07cf2 /src
RUN pip install --no-cache-dir --target /site -r /src/requirements.txt && rm -rf /src/.github
FROM node:22-bookworm-slim AS ui-chambre-noire
COPY --from=py-chambre-noire /src /build
WORKDIR /build/frontend
RUN npm ci --no-audit --no-fund && npx vite build --outDir /out --emptyOutDir

# ---------- Comptoir 0.8.4 (comptoir @ 591524f) ----------
FROM python:3.12-slim-bookworm AS py-comptoir
RUN apt-get update && apt-get install -y --no-install-recommends gcc libffi-dev && rm -rf /var/lib/apt/lists/*
ADD --keep-git-dir=false https://github.com/baloodusudouest/comptoir.git#591524fca3f7a326492b3ac1562de71a092084a9 /src
RUN pip install --no-cache-dir --target /site -r /src/requirements.txt && rm -rf /src/.github
FROM node:22-bookworm-slim AS ui-comptoir
COPY --from=py-comptoir /src /build
WORKDIR /build/frontend
RUN npm ci --no-audit --no-fund && npx vite build --outDir /out --emptyOutDir

# ---------- Douze points 1.22.1 (douze-points @ 172b036) ----------
FROM python:3.12-slim-bookworm AS py-douze-points
RUN apt-get update && apt-get install -y --no-install-recommends gcc libffi-dev && rm -rf /var/lib/apt/lists/*
ADD --keep-git-dir=false https://github.com/baloodusudouest/douze-points.git#172b0362fe4cc082bc7e3e288b780411e3e34f63 /src
RUN pip install --no-cache-dir --target /site -r /src/requirements.txt && rm -rf /src/.github
FROM node:22-bookworm-slim AS ui-douze-points
COPY --from=py-douze-points /src /build
WORKDIR /build/frontend
RUN npm ci --no-audit --no-fund && npx vite build --outDir /out --emptyOutDir

# ---------- Gazette 0.33.1 (gazette @ 9ad9e3d) ----------
FROM python:3.12-slim-bookworm AS py-gazette
RUN apt-get update && apt-get install -y --no-install-recommends gcc libffi-dev && rm -rf /var/lib/apt/lists/*
ADD --keep-git-dir=false https://github.com/baloodusudouest/gazette.git#9ad9e3de5357c222a7eabb0a78e84dfa401c35ac /src
RUN pip install --no-cache-dir --target /site -r /src/requirements.txt && rm -rf /src/.github
FROM node:22-bookworm-slim AS ui-gazette
COPY --from=py-gazette /src /build
WORKDIR /build/frontend
RUN npm ci --no-audit --no-fund && npx vite build --outDir /out --emptyOutDir

# ---------- Kit d'urgence 2.7.4 (kit-urgence @ 62e18ee) ----------
FROM python:3.12-slim-bookworm AS py-kit-urgence
RUN apt-get update && apt-get install -y --no-install-recommends gcc libffi-dev && rm -rf /var/lib/apt/lists/*
ADD --keep-git-dir=false https://github.com/baloodusudouest/kit-urgence.git#62e18ee4b93d8faf5698ca304f9e8c3230b2c623 /src
RUN pip install --no-cache-dir --target /site -r /src/requirements.txt && rm -rf /src/.github
FROM node:22-bookworm-slim AS ui-kit-urgence
COPY --from=py-kit-urgence /src /build
WORKDIR /build/frontend
RUN npm ci --no-audit --no-fund && npx vite build --outDir /out --emptyOutDir

# ---------- Millésime 2.16.4 (millesime @ fd2c58c) ----------
FROM python:3.12-slim-bookworm AS py-millesime
RUN apt-get update && apt-get install -y --no-install-recommends gcc libffi-dev && rm -rf /var/lib/apt/lists/*
ADD --keep-git-dir=false https://github.com/baloodusudouest/millesime.git#fd2c58cf53169cda7771505bc924f071c63a7ed9 /src
RUN pip install --no-cache-dir --target /site -r /src/requirements.txt && rm -rf /src/.github
FROM node:22-bookworm-slim AS ui-millesime
COPY --from=py-millesime /src /build
WORKDIR /build/frontend
RUN npm ci --no-audit --no-fund && npx vite build --outDir /out --emptyOutDir

# ---------- Scriptorium 0.8.5 (scriptorium @ 8f443a0) ----------
FROM python:3.12-slim-bookworm AS py-scriptorium
RUN apt-get update && apt-get install -y --no-install-recommends gcc libffi-dev && rm -rf /var/lib/apt/lists/*
ADD --keep-git-dir=false https://github.com/baloodusudouest/scriptorium.git#8f443a061281f017f87c0f65c147de53dfd9d7fb /src
RUN pip install --no-cache-dir --target /site -r /src/requirements.txt && rm -rf /src/.github
FROM node:22-bookworm-slim AS ui-scriptorium
COPY --from=py-scriptorium /src /build
WORKDIR /build/frontend
RUN npm ci --no-audit --no-fund && npx vite build --outDir /out --emptyOutDir

# ---------- Sillage 0.28.1 (sillage @ e312b46) ----------
FROM python:3.12-slim-bookworm AS py-sillage
RUN apt-get update && apt-get install -y --no-install-recommends gcc libffi-dev && rm -rf /var/lib/apt/lists/*
ADD --keep-git-dir=false https://github.com/baloodusudouest/sillage.git#e312b46f3d6bab7c90a4d5a1ca83132c67da6fe6 /src
RUN pip install --no-cache-dir --target /site -r /src/requirements.txt && rm -rf /src/.github
FROM node:22-bookworm-slim AS ui-sillage
COPY --from=py-sillage /src /build
WORKDIR /build/frontend
RUN npm ci --no-audit --no-fund && npx vite build --outDir /out --emptyOutDir

# ---------- Transhumance 0.10.3 (transhumance @ 19ec999) ----------
FROM python:3.12-slim-bookworm AS py-transhumance
RUN apt-get update && apt-get install -y --no-install-recommends gcc libffi-dev && rm -rf /var/lib/apt/lists/*
ADD --keep-git-dir=false https://github.com/baloodusudouest/transhumance.git#19ec9993e48ea163c09f16049e3ec423b4245a51 /src
RUN pip install --no-cache-dir --target /site -r /src/requirements.txt && rm -rf /src/.github
FROM node:22-bookworm-slim AS ui-transhumance
COPY --from=py-transhumance /src /build
WORKDIR /build/frontend
RUN npm ci --no-audit --no-fund && npx vite build --outDir /out --emptyOutDir

# ---------- Éphéméride 3.4.1 (verif-dates-photos @ ffd0f1b) ----------
FROM python:3.12-slim-bookworm AS py-ephemeride
RUN apt-get update && apt-get install -y --no-install-recommends gcc libffi-dev && rm -rf /var/lib/apt/lists/*
ADD --keep-git-dir=false https://github.com/baloodusudouest/verif-dates-photos.git#ffd0f1bf4c19e8dfa042bb1b969d85ab8d49f982 /src
RUN pip install --no-cache-dir --target /site -r /src/requirements.txt && rm -rf /src/.github
FROM node:22-bookworm-slim AS ui-ephemeride
COPY --from=py-ephemeride /src /build
WORKDIR /build/frontend
RUN npm ci --no-audit --no-fund && npx vite build --outDir /out --emptyOutDir

# ---------- Bastide 1.11.2 (bastide @ c625dcc, dépôt privé : image ghcr.io/baloodusudouest/bastide:1.11.2) ----------
FROM ghcr.io/baloodusudouest/bastide:1.11.2 AS img-bastide

# ---------- Registre 0.6.2 (registre @ 2824965) ----------
FROM python:3.12-slim-bookworm AS py-registre
RUN apt-get update && apt-get install -y --no-install-recommends gcc libffi-dev && rm -rf /var/lib/apt/lists/*
ADD --keep-git-dir=false https://github.com/baloodusudouest/registre.git#282496517473ad52e23715f3176d6f11ef518a92 /src
RUN pip install --no-cache-dir --target /site -r /src/requirements.txt && rm -rf /src/.github
FROM node:22-bookworm-slim AS ui-registre
COPY --from=py-registre /src /build
WORKDIR /build/frontend
RUN npm ci --no-audit --no-fund && npx vite build --outDir /out --emptyOutDir

# ---------- Image d'exécution ----------
FROM python:3.12-slim-bookworm
LABEL org.opencontainers.image.title="bac-a-sable" \
      org.opencontainers.image.description="Bac à sable : les applis maison lancées à la demande sur une fausse maison" \
      org.opencontainers.image.source="https://github.com/baloodusudouest/bac-a-sable"

# Paquets système de toutes les applis embarquées : gosu, tzdata (toutes) ; polices (carnet, kit) ;
# tesseract, pango, harfbuzz (Scriptorium, Kit) ; qpdf, pandoc (Kit) ; exiftool, ffmpeg (Éphéméride)
COPY --from=pandoc /pandoc.deb /tmp/pandoc.deb
RUN apt-get update && apt-get install -y --no-install-recommends \
        gosu tzdata fonts-dejavu-core tesseract-ocr libpango-1.0-0 libpangoft2-1.0-0 libharfbuzz0b \
        libharfbuzz-subset0 qpdf libimage-exiftool-perl ffmpeg /tmp/pandoc.deb \
    && rm -rf /var/lib/apt/lists/* /tmp/pandoc.deb

COPY --from=roues /wheels /wheels
RUN pip install --no-cache-dir /wheels/* && rm -rf /wheels
COPY --from=commun /commun /applis/_commun
COPY --from=py-anneau /src /applis/anneau/src
COPY --from=py-anneau /site /applis/anneau/site
COPY --from=ui-anneau /out /applis/anneau/src/app/static
COPY --from=py-carnet /src /applis/carnet/src
COPY --from=py-carnet /site /applis/carnet/site
COPY --from=ui-carnet /out /applis/carnet/src/app/static
COPY --from=py-chambre-noire /src /applis/chambre-noire/src
COPY --from=py-chambre-noire /site /applis/chambre-noire/site
COPY --from=ui-chambre-noire /out /applis/chambre-noire/src/app/static
COPY --from=py-comptoir /src /applis/comptoir/src
COPY --from=py-comptoir /site /applis/comptoir/site
COPY --from=ui-comptoir /out /applis/comptoir/src/app/static
COPY --from=py-douze-points /src /applis/douze-points/src
COPY --from=py-douze-points /site /applis/douze-points/site
COPY --from=ui-douze-points /out /applis/douze-points/src/app/static
COPY --from=py-gazette /src /applis/gazette/src
COPY --from=py-gazette /site /applis/gazette/site
COPY --from=ui-gazette /out /applis/gazette/src/app/static
COPY --from=py-kit-urgence /src /applis/kit-urgence/src
COPY --from=py-kit-urgence /site /applis/kit-urgence/site
COPY --from=ui-kit-urgence /out /applis/kit-urgence/src/app/static
COPY --from=py-millesime /src /applis/millesime/src
COPY --from=py-millesime /site /applis/millesime/site
COPY --from=ui-millesime /out /applis/millesime/src/app/static
COPY --from=py-scriptorium /src /applis/scriptorium/src
COPY --from=py-scriptorium /site /applis/scriptorium/site
COPY --from=ui-scriptorium /out /applis/scriptorium/src/app/static
COPY --from=py-sillage /src /applis/sillage/src
COPY --from=py-sillage /site /applis/sillage/site
COPY --from=ui-sillage /out /applis/sillage/src/app/static
COPY --from=py-transhumance /src /applis/transhumance/src
COPY --from=py-transhumance /site /applis/transhumance/site
COPY --from=ui-transhumance /out /applis/transhumance/src/app/static
COPY --from=py-ephemeride /src /applis/ephemeride/src
COPY --from=py-ephemeride /site /applis/ephemeride/site
COPY --from=ui-ephemeride /out /applis/ephemeride/src/app/static
COPY --from=img-bastide /app /applis/bastide/src
COPY --from=img-bastide /usr/local/lib/python3.12/site-packages /applis/bastide/site
COPY --from=py-registre /src /applis/registre/src
COPY --from=py-registre /site /applis/registre/site
COPY --from=ui-registre /out /applis/registre/src/app/static
# Chromium de Gazette, installé par sa propre version de Playwright
ENV PLAYWRIGHT_BROWSERS_PATH=/ms-playwright
RUN if [ -d /applis/gazette/site/playwright ]; then \
        PYTHONPATH=/applis/gazette/site python -m playwright install --with-deps chromium \
        && chmod -R a+rX /ms-playwright && rm -rf /var/lib/apt/lists/*; fi

WORKDIR /app
COPY applis.yaml ./applis.yaml
COPY app ./app
COPY garde ./garde
COPY lanceurs ./lanceurs
COPY tests ./tests
COPY docs/flux-maison.json ./docs/flux-maison.json
COPY --from=interface /app/static ./app/static
COPY entrypoint.sh /entrypoint.sh
RUN chmod 755 /entrypoint.sh && chmod -R a+rX /applis /app

ENV TZ=Europe/Paris \
    BAC_DATA=/data \
    BAC_APPLIS=/applis \
    BAC_PORT=8104 \
    PYTHONUNBUFFERED=1

EXPOSE 8104 8110-8123
HEALTHCHECK --interval=60s --timeout=5s --retries=3 \
  CMD python -c "import urllib.request;urllib.request.urlopen('http://127.0.0.1:8104/health')" || exit 1
ENTRYPOINT ["/entrypoint.sh"]
