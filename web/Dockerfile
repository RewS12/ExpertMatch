FROM node:22-alpine
WORKDIR /app
ENV NEXT_TELEMETRY_DISABLED=1
COPY package*.json .
RUN npm install --no-audit --no-fund
COPY . .
RUN npm run build
CMD ["npm","start"]
