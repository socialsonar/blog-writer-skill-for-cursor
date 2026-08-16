# Blog writer skill for Cursor

Cursor port of [AgriciDaniel/claude-blog](https://github.com/AgriciDaniel/claude-blog) (MIT).

Gives Cursor a `/blog` skill suite: write, rewrite, analyze, brief, outline, SEO, and related workflows. Optional hero images use Gemini. Optional hosting uses S3.

Playwright is not included. Markdown, review, Gemini heroes, and S3 still work.

<img width="890" height="348" alt="image" src="https://github.com/user-attachments/assets/a6d6fdf6-43d9-4798-afaf-d74277be4588" />

<img width="900" height="539" alt="image" src="https://github.com/user-attachments/assets/864fda30-580f-4b9c-b6e2-45ad451f8aa2" />

<img width="882" height="597" alt="image" src="https://github.com/user-attachments/assets/98115c34-5c57-486b-bfcb-73f4b991a105" />

<img width="888" height="504" alt="image" src="https://github.com/user-attachments/assets/dc93a812-909c-4f3f-870e-df1aa3017d16" />


Check the results at [Clip Sonar Blog](https://clipsonar.com/blog)

## Requirements

- [Cursor](https://cursor.com)
- Python 3.11+
- For images: a Google AI / Gemini API key
- For hosting: AWS CLI (`aws s3 cp`) and a bucket that allows public `GetObject` on your prefix

## Install

```bash
git clone git@github.com:socialsonar/blog-writer-skill-for-cursor.git
cd blog-writer-skill-for-cursor
cp .env.example .env
# fill .env, then:
chmod +x install.sh
./install.sh
```

Restart Cursor chats after install. Then ask Cursor to write or rewrite a blog post.

### Where it installs

| Command | Destination |
|---|---|
| `./install.sh` | `~/.cursor` (user-wide) |
| `./install.sh --project` | `./.cursor` in the current directory |
| `./install.sh --dest /path/to/your-project` | `/path/to/your-project/.cursor` |

`--dest /path/to/your-project/.cursor` uses that folder as-is.

The installer copies skills, agents, and scripts, copies `.env` to `<cursor-dir>/skills/blog/.env` (mode 600), and creates a Python venv with `textstat` and `beautifulsoup4`.

### Uninstall

```bash
./install.sh --uninstall
./install.sh --project --uninstall
./install.sh --dest /path/to/your-project --uninstall
```

## Configure

`.env` is local only. Do not commit it. `install.sh` copies it to the install location.

| Variable | Purpose |
|---|---|
| `GOOGLE_API_KEY` or `GOOGLE_AI_API_KEY` | Gemini image generation (same key is fine) |
| `BLOG_S3_BUCKET` | Public-read bucket for objects under your prefix |
| `BLOG_S3_REGION` | Bucket region |
| `BLOG_S3_PREFIX` | Object prefix, default `blog` |

AWS credentials stay in `~/.aws`. The helper does not embed a bucket name.

```env
GOOGLE_API_KEY=
GOOGLE_AI_API_KEY=
BLOG_S3_BUCKET=your-public-blog-media-bucket
BLOG_S3_REGION=us-east-1
BLOG_S3_PREFIX=blog
```

## Image helper

After a user-wide install:

```bash
python3 ~/.cursor/scripts/blog_image_host.py \
  --topic "article title" \
  --out ./draft \
  --slug my-post \
  --kind hero \
  --json
```

`--kind` is `hero`, `inline`, or `og`. The script writes a local file, uploads to `s3://$BLOG_S3_BUCKET/$BLOG_S3_PREFIX/<slug>/<kind>.<ext>`, and prints a public HTTPS URL.

## License

MIT. Upstream methodology is from AgriciDaniel/claude-blog. See `LICENSE` and `NOTICE`.
