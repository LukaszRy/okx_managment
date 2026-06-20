FROM node:20

WORKDIR /app

COPY ./frontend/package*.json ./
RUN npm install --legacy-peer-deps

COPY ./frontend/ .

# Expose the default Angular port
EXPOSE 4200

# Run ng serve via npm start, and force it to allow external connections (--host 0.0.0.0)
CMD ["npm", "start", "--", "--host", "0.0.0.0", "--poll", "2000"]