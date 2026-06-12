FROM node:20-slim

WORKDIR /app

# Install system deps for @discordjs/opus and sodium
RUN apt-get update && apt-get install -y \
  python3 \
  make \
  g++ \
  libtool \
  autoconf \
  automake \
  && rm -rf /var/lib/apt/lists/*

# Copy workspace root package files
COPY package.json ./
COPY packages/shared/package.json ./packages/shared/
COPY apps/bot/package.json ./apps/bot/

# Install all deps
RUN npm install

# Copy source
COPY packages/shared ./packages/shared
COPY apps/bot ./apps/bot

# Build shared + bot
RUN npm run build --workspace=packages/shared || true
RUN npm run build --workspace=apps/bot

WORKDIR /app/apps/bot

CMD ["node", "dist/index.js"]
