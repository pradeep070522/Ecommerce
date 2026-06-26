# 🚀 Shop With Me — Vercel Deployment Guide

## Prerequisites
- Vercel account (vercel.com — free tier works!)
- GitHub account
- PostgreSQL database (Neon.tech — free tier recommended)

---

## Step 1: Get a Free PostgreSQL Database (Neon.tech)

1. Go to **https://neon.tech** and create a free account
2. Click **"Create Project"** → name it `shopwithme`
3. Copy the **Connection String** — looks like:
   ```
   postgresql://user:password@ep-xxx.neon.tech/neondb?sslmode=require
   ```
4. Save this — you'll need it in Step 3

---

## Step 2: Push Code to GitHub

```bash
# In your project folder (shopverse_ecommerce/)
cd ecommerce

# Initialize git (if not already)
git init
git add .
git commit -m "Initial Shop With Me deployment"

# Create GitHub repo at github.com → New repository
# Then link it:
git remote add origin https://github.com/YOUR_USERNAME/shopwithme.git
git branch -M main
git push -u origin main
```

---

## Step 3: Set Up Environment Variables

Create a `.env` file locally (already have `.env.example` — copy it):

```bash
# Windows
copy .env.example .env

# Then edit .env with these values:
```

**Required environment variables:**
```env
SECRET_KEY=your-super-secret-key-here-make-it-long-and-random
DEBUG=False
ALLOWED_HOSTS=.vercel.app,localhost,127.0.0.1
DATABASE_URL=postgresql://user:password@ep-xxx.neon.tech/neondb?sslmode=require
```

**Optional (for payments):**
```env
RAZORPAY_KEY_ID=rzp_live_xxxxx
RAZORPAY_KEY_SECRET=your_secret
```

**Optional (for email OTP):**
```env
EMAIL_HOST=smtp.gmail.com
EMAIL_PORT=587
EMAIL_HOST_USER=your@gmail.com
EMAIL_HOST_PASSWORD=your-app-password
DEFAULT_FROM_EMAIL=Shop With Me <your@gmail.com>
```

> 💡 **Generate SECRET_KEY:** Run this in Python:
> ```python
> python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
> ```

---

## Step 4: Deploy to Vercel

### Option A: Via Vercel Dashboard (Easiest)

1. Go to **https://vercel.com/dashboard**
2. Click **"Add New Project"**
3. Click **"Import Git Repository"** → select your GitHub repo
4. **Framework Preset:** Select **"Other"**
5. **Root Directory:** Leave blank (or set to `ecommerce/` if needed)
6. **Build Command:** `./build_files.sh`
7. **Output Directory:** `staticfiles`
8. Click **"Environment Variables"** → Add each variable from Step 3
9. Click **"Deploy"** 🚀

### Option B: Via Vercel CLI

```bash
# Install Vercel CLI
npm install -g vercel

# Login
vercel login

# In your ecommerce/ folder:
cd ecommerce
vercel

# Follow the prompts:
# - Set up and deploy? YES
# - Which scope? (your account)
# - Link to existing project? NO
# - Project name: shopwithme
# - Directory: ./

# Add environment variables:
vercel env add SECRET_KEY
vercel env add DATABASE_URL
vercel env add DEBUG

# Deploy to production:
vercel --prod
```

---

## Step 5: After Deployment

### Run Database Migrations
After first deploy, open Vercel dashboard → Functions → Terminal, OR use:

```bash
# Via Vercel CLI
vercel run python manage.py migrate
vercel run python manage.py seed_demo_data
vercel run python manage.py createsuperuser
```

### Collect Static Files
The `build_files.sh` script handles this automatically:
```bash
#!/bin/bash
pip install -r requirements.txt
python manage.py collectstatic --noinput
python manage.py migrate
```

---

## Step 6: Configure Custom Domain (Optional)

1. Vercel Dashboard → Your Project → Settings → Domains
2. Add your domain: `shopwithme.com`
3. Follow DNS configuration instructions
4. Update `ALLOWED_HOSTS` in environment variables:
   ```
   ALLOWED_HOSTS=shopwithme.com,.vercel.app,localhost
   ```

---

## 🔧 Troubleshooting

### Error: `ALLOWED_HOSTS` mismatch
```env
ALLOWED_HOSTS=.vercel.app,yourapp.vercel.app,localhost,127.0.0.1
```

### Error: Static files not loading
Make sure `build_files.sh` runs `collectstatic`. Check Vercel build logs.

### Error: Database connection failed
- Verify Neon.tech connection string
- Make sure `?sslmode=require` is at the end of the URL
- Check DATABASE_URL env variable is set in Vercel

### Error: `ModuleNotFoundError`
All packages are in `requirements.txt`. Check Vercel build logs for which package failed.

---

## 📁 Project File Structure

```
ecommerce/
├── vercel.json          ← Vercel configuration
├── build_files.sh       ← Build script (runs on deploy)
├── requirements.txt     ← Python dependencies
├── .env.example         ← Copy this to .env
├── manage.py
├── ecommerce/
│   ├── settings.py      ← Main settings
│   ├── wsgi.py          ← WSGI entry point
│   └── urls.py
├── accounts/            ← User authentication
├── products/            ← Product catalog
├── cart/                ← Shopping cart
├── orders/              ← Order management
├── payments/            ← Razorpay integration
├── dashboard/           ← Admin dashboard
├── static/              ← CSS, JS, images
├── staticfiles/         ← Collected static files (auto-generated)
└── templates/           ← HTML templates
```

---

## 🔑 Admin Credentials (After seed_demo_data)
- **URL:** `https://yourapp.vercel.app/dashboard/`
- **Email:** `admin@shopverse.com`
- **Password:** `admin123`
- **Django Admin:** `https://yourapp.vercel.app/django-admin/`

> ⚠️ **Important:** Change admin password immediately after deployment!

---

## 📱 OTP Setup for Production

Currently OTP is printed to console (development mode).
For production SMS OTP, integrate **2Factor.in** (India):

1. Sign up at https://2factor.in
2. Get API key
3. Add to `.env`:
   ```env
   TWOFACTOR_API_KEY=your-api-key
   ```
4. Uncomment the SMS code in `accounts/views.py` → `_send_phone_otp()`

---

## ✅ Deployment Checklist

- [ ] GitHub repo created and code pushed
- [ ] Neon.tech PostgreSQL database created
- [ ] `.env` variables set in Vercel
- [ ] `SECRET_KEY` is long and random
- [ ] `DEBUG=False` in production
- [ ] Migrations run after deploy
- [ ] Admin password changed
- [ ] Custom domain configured (optional)
- [ ] Razorpay keys added (for online payments)
- [ ] Email SMTP configured (for OTP emails)

---

*Made with ❤️ — Shop With Me v4.0*
