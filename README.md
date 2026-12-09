# Banumati daily website check

Every day at 9:00 AM (India time), GitHub visits the website and checks:

1. the home page loads
2. the saree data loads (what the shop shows)
3. WordPress and its database answer

If something is down, GitHub emails you. The daily visit also keeps the free hosting account in use.

## Set up once (about 5 minutes)

1. Sign in at github.com and click **New repository**. Name it `banumati-site-check`, choose **Private**, then **Create repository**.
2. On the new repository page, click **uploading an existing file**.
3. Drag in **everything inside this folder**, including the hidden `.github` folder:
   - `check_site.py`
   - `requirements.txt`
   - `README.md`
   - `.github/workflows/daily-check.yml`

   Windows hides folders starting with a dot. In File Explorer, use **View → Show → Hidden items**. If the `.github` folder won't drag in, create the file on GitHub instead: **Add file → Create new file**, type the name `.github/workflows/daily-check.yml`, and paste its contents.
4. Click **Commit changes**.
5. Open the **Actions** tab. If asked, click **I understand my workflows, go ahead and enable them**.
6. Click **Daily website check** → **Run workflow** → **Run workflow** to test it now. After about a minute a green ✓ means all is well; click the run to see the results table.

## Good to know

- **Emails:** GitHub emails you only when a check fails. Make sure **Settings → Notifications → Actions** is set to email you for failed workflows.
- **Database alerts:** if only "WordPress + database" fails, the shop still works (it reads the saved data file). It's usually a short InfinityFree outage, and the next day's check normally passes again.
- **New domain later:** in the repository, go to **Settings → Secrets and variables → Actions → Variables**, add `SITE_URL` with the new address (for example `https://banumatisarees.com`), and no code changes are needed.
- **Monthly file:** once a month the check saves a small `last-check.txt`. This stops GitHub from pausing the schedule, which it does in repositories with no activity for 60 days.
- **Cost:** a private repository gets 2,000 free Actions minutes a month. This uses about 1 minute a day.
