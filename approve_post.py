name: Daily Pothigai Edit Automation
on:
  workflow_dispatch:
    inputs:
      force_publish:
        description: 'Publish pending post right now (true/false)'
        required: false
        default: 'true'
  schedule:
    - cron: '*/15 * * * *'
permissions:
  contents: write
jobs:
  build-and-publish:
    runs-on: ubuntu-latest
    steps:
      - name: Checkout repository
        uses: actions/checkout@v4
      - name: Set up Python
        uses: actions/setup-python@v5
        with:
          python-version: '3.11'
      - name: Check Telegram approval and publish
        env:
          TG_BOT_TOKEN: ${{ secrets.TG_BOT_TOKEN }}
          TG_CHAT_ID: ${{ secrets.TG_CHAT_ID }}
          SMTP_USER: ${{ secrets.SMTP_USER }}
          SMTP_PASS: ${{ secrets.SMTP_PASS }}
          SMTP_FROM: ${{ secrets.SMTP_FROM }}
          BLOGGER_DRAFT_EMAIL: ${{ secrets.BLOGGER_DRAFT_EMAIL }}
          FORCE_PUBLISH: ${{ github.event.inputs.force_publish || 'false' }}
        run: python approve_post.py
      - name: Check IST schedule window
        id: time_gate
        run: |
          IST_HOUR=$(TZ='Asia/Kolkata' date +%H)
          echo "Current IST Hour: $IST_HOUR"
          if [ "${{ github.event_name }}" = "workflow_dispatch" ] || [ "$IST_HOUR" -ge 7 ]; then
            echo "run_gen=true" >> $GITHUB_OUTPUT
          else
            echo "run_gen=false" >> $GITHUB_OUTPUT
          fi
      - name: Generate daily Pothigai Edit post
        if: steps.time_gate.outputs.run_gen == 'true'
        env:
          GEMINI_API_KEY: ${{ secrets.GEMINI_API_KEY }}
          GROQ_API_KEY: ${{ secrets.GROQ_API_KEY }}
          TG_BOT_TOKEN: ${{ secrets.TG_BOT_TOKEN }}
          TG_CHAT_ID: ${{ secrets.TG_CHAT_ID }}
          AMAZON_TAG: ${{ secrets.AMAZON_TAG }}
        run: python run_daily.py
      - name: Commit and push updates
        run: |
          git config user.name "github-actions[bot]"
          git config user.email "github-actions[bot]@https://github.com"
          git add -A
          git diff --staged --quiet || git commit -m "Update state"
          git push
