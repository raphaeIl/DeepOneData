# DeepOne Master Data Downloader

Downloads game master data tables from the DeepOne API.

## GitHub Actions

Runs every 3 days or manually via Actions tab → "Run workflow".

## Adding New Endpoints

Update `ENDPOINT_MAPPING` in `deepone_data_downloader.py`:

```python
ENDPOINT_MAPPING = {
    "getMasterNewData": "new/getMasterData",
}
```
