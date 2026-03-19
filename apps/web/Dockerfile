FROM node:20-alpine AS deps
WORKDIR /repo
RUN corepack enable

COPY package.json pnpm-workspace.yaml turbo.json tsconfig.base.json ./
COPY apps/web/package.json ./apps/web/package.json

RUN pnpm install --filter apps-web...

FROM node:20-alpine AS builder
WORKDIR /repo
RUN corepack enable

COPY --from=deps /repo/node_modules ./node_modules
COPY . .

RUN pnpm --filter apps-web... build

FROM node:20-alpine AS runner
WORKDIR /repo

ENV NODE_ENV=production

RUN corepack enable

RUN addgroup -S app && adduser -S app -G app
USER app

COPY --from=builder /repo/node_modules ./node_modules
COPY --from=builder /repo/apps/web/.next ./apps/web/.next
COPY --from=builder /repo/apps/web/public ./apps/web/public
COPY --from=builder /repo/apps/web/package.json ./apps/web/package.json
COPY --from=builder /repo/apps/web/next.config.js ./apps/web/next.config.js

EXPOSE 3000
WORKDIR /repo/apps/web
CMD ["pnpm", "start"]

