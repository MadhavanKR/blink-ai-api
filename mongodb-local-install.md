# MongoDB Local Installation Guide (macOS & Linux)

Simple, step-by-step instructions to install **MongoDB Community Edition** locally.

---

## macOS (using Homebrew)

1. Install Homebrew (if not installed)
```bash
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
```

2. Add MongoDB tap
```bash
brew tap mongodb/brew
```

3. Install MongoDB
```bash
brew install mongodb-community
```

4. Start MongoDB service
```bash
brew services start mongodb-community
```

5. Verify installation
```bash
mongosh
```

---

## Linux (Ubuntu / Debian)

1. Import MongoDB GPG key
```bash
curl -fsSL https://pgp.mongodb.com/server-7.0.asc | \
sudo gpg -o /usr/share/keyrings/mongodb-server-7.0.gpg --dearmor
```

2. Add MongoDB repository
```bash
echo "deb [ signed-by=/usr/share/keyrings/mongodb-server-7.0.gpg ] \
https://repo.mongodb.org/apt/ubuntu jammy/mongodb-org/7.0 multiverse" | \
sudo tee /etc/apt/sources.list.d/mongodb-org-7.0.list
```

3. Install MongoDB
```bash
sudo apt update
sudo apt install -y mongodb-org
```

4. Start MongoDB
```bash
sudo systemctl start mongod
```

5. Verify installation
```bash
mongosh
```

---

## Common Info

- Default port: `27017`
- Data directory: `/var/lib/mongodb`
- Check status (Linux):
```bash
sudo systemctl status mongod
```

---


