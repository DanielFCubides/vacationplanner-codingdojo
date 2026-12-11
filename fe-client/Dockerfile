# Stage: dev — hot-reload development server
FROM node:20-alpine AS dev

WORKDIR /app

COPY package.json ./
RUN npm install
COPY . .

EXPOSE 3001

CMD ["npm", "run", "dev", "--", "--host", "0.0.0.0"]

# Stage: prod — static build served by nginx
FROM node:20-alpine AS build

WORKDIR /app

ARG VITE_AUTH_BACKEND_URL
ARG VITE_KEYCLOAK_URL
ARG VITE_KEYCLOAK_REALM
ARG VITE_KEYCLOAK_CLIENT_ID
ARG VITE_KEYCLOAK_REDIRECT_URI
ARG VITE_KEYCLOAK_SCOPES
ENV VITE_AUTH_BACKEND_URL=${VITE_AUTH_BACKEND_URL}
ENV VITE_KEYCLOAK_URL=${VITE_KEYCLOAK_URL}
ENV VITE_KEYCLOAK_REALM=${VITE_KEYCLOAK_REALM}
ENV VITE_KEYCLOAK_CLIENT_ID=${VITE_KEYCLOAK_CLIENT_ID}
ENV VITE_KEYCLOAK_REDIRECT_URI=${VITE_KEYCLOAK_REDIRECT_URI}
ENV VITE_KEYCLOAK_SCOPES=${VITE_KEYCLOAK_SCOPES}

COPY package.json ./
RUN npm install

COPY . .
RUN test -n "$VITE_AUTH_BACKEND_URL" && test -n "$VITE_KEYCLOAK_URL" \
    && test -n "$VITE_KEYCLOAK_REALM" && test -n "$VITE_KEYCLOAK_CLIENT_ID" \
    && test -n "$VITE_KEYCLOAK_REDIRECT_URI" && npm run build

FROM nginx:alpine AS prod

COPY --from=build /app/dist /usr/share/nginx/html

EXPOSE 80

CMD ["nginx", "-g", "daemon off;"]
