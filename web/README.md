# Neiva Economic Lab — Oráculo Laboral (`web/`)

Interfaz estática (React + Vite + TypeScript) del Módulo 1 del observatorio **Neiva Economic Lab**. Consume únicamente agregados y predicciones precalculadas (`src/data/oraculo_laboral_neiva_2025.json`, 64 perfiles demográficos de la GEIH DANE 2025) sin backend ni microdatos personales.

## Desarrollo local

Desde la raíz del repositorio:

```bash
npm --prefix web ci
npm --prefix web run dev
```

Compilación de producción y previsualización local:

```bash
npm --prefix web run build
npm --prefix web run preview
```

## Variables de entorno soportadas en build

| Variable | Uso | Fallback en local |
| :--- | :--- | :--- |
| `VITE_SITE_URL` | URL pública absoluta del sitio (ej. `https://usuario.github.io/neiva-economic-lab`) para `og:image`, `twitter:image` y `og:url` (`og-image.png`, 1200×630). | `./og-image.png` |
| `VITE_REPO_URL` | URL pública del repositorio Git mostrada como enlace clicable en la ficha metodológica. | Texto plano con nombre del repositorio y rutas reproducibles. |

## Despliegue en GitHub Pages (automático)

El flujo [`.github/workflows/deploy-web.yml`](../.github/workflows/deploy-web.yml) compila `web/dist/` y despliega automáticamente en GitHub Pages en cada `push` a `main`:

1. En GitHub, abre **Settings → Pages → Build and deployment → Source** y selecciona **GitHub Actions**.
2. El workflow inyecta automáticamente `VITE_SITE_URL` desde `actions/configure-pages` y `VITE_REPO_URL` desde el contexto del repositorio (puedes sobrescribir cualquiera de las dos definiéndolas en **Settings → Secrets and variables → Actions → Variables**, por ejemplo al usar dominio propio).

## Alternativa de despliegue en Cloudflare Pages

1. Conecta el repositorio en **Cloudflare Dashboard → Workers & Pages → Create → Pages**.
2. Configura los parámetros de build:
   - **Root directory:** `web`
   - **Build command:** `npm run build`
   - **Build output directory:** `dist`
   - **Node.js version:** `22` (`NODE_VERSION=22`)
3. Añade las variables de entorno en Cloudflare Pages (Production y Preview):
   - `VITE_SITE_URL`: `https://<tu-subdominio>.pages.dev` (o tu dominio personalizado)
   - `VITE_REPO_URL`: `https://github.com/<usuario>/neiva-economic-lab`

## Privacidad e higiene de datos

- `data/raw/*` y `data/processed/*` están excluidos en `.gitignore`.
- `web/src/data/oraculo_laboral_neiva_2025.json` sí se versiona porque contiene exclusivamente estimaciones agregadas y coeficientes estadísticos (cero datos personales identificables).
