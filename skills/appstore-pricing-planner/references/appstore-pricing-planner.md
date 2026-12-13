# App Store Pricing Planner Command Reference

The setup examples create products and configure pricing. Use them only
for authorized product creation. Skip setup for existing products.

## Subscriptions

New product setup:

```bash
asc subscriptions setup --app "APP_ID" --group-reference-name "Pro" \
  --reference-name "Pro Monthly" --product-id "com.example.pro.monthly" \
  --subscription-period ONE_MONTH --locale "en-US" --display-name "Pro Monthly" \
  --description "Unlock everything" --price "9.99" --price-territory "USA" \
  --territories "USA,CAN,GBR" --output json
```

Inspect first:

```bash
asc subscriptions pricing summary --subscription-id "SUB_ID" --territory "USA"
asc subscriptions pricing prices list --subscription-id "SUB_ID" --paginate
```

For CSV imports provide `territory` and local `price`. Check the installed
help for `currency_code`, `start_date`, `preserved` or `preserve_current_price`,
`price_point_id` and `plan_type`. Prices are in each territory's currency.
Inspect the effective date for every row. The importer can automatically
schedule a live price when the date is omitted.

```bash
asc subscriptions pricing prices import --subscription-id "SUB_ID" --input "./prices.csv" --dry-run --output table
```

Only for an authorized, unchanged plan, replace `--dry-run` with `--confirm`.
The importer can continue after a row fails. Verify each result by territory
and billing plan. Where supported, `MONTHLY` means a monthly payment with a
12-month commitment and requires matching availability. A regular monthly
subscription need not use that plan.

For a single approved override select one of `--price-point`, `--price` or
`--tier`. Check `--start-date` and `--preserved`. Avoid `--force` for routine
retries because it can rewrite the entire equalized price matrix.

```bash
asc subscriptions pricing prices set --subscription-id "SUB_ID" --price-point "PRICE_POINT_ID" --territory "DEU"
```

Check `asc subscriptions pricing availability view --subscription-id "SUB_ID"`
before any separate availability change. Review the complete territory set,
including any removals, and check `asc subscriptions pricing availability edit --help`
for billing-mode flags and confirmation.

## IAP

New product setup:

```bash
asc iap setup --app "APP_ID" --type NON_CONSUMABLE \
  --reference-name "Pro Lifetime" --product-id "com.example.pro.lifetime" \
  --locale "en-US" --display-name "Pro Lifetime" --description "Unlock everything" \
  --price "9.99" --base-territory "USA" --output json
```

Inspect existing IAP prices and schedules before a change.

```bash
asc iap pricing summary --iap-id "IAP_ID" --territory "USA"
asc iap pricing price-points list --iap-id "IAP_ID" --territory "USA" --paginate --price "9.99"
asc iap pricing schedules view --iap-id "IAP_ID"
```

Review `asc iap pricing schedules create --help`. A single price without
a start date can take effect immediately. Check its Pacific date restriction
before specifying a date. For a schedule of price point IDs and dates, use
the supported `--prices` format. Verify the base and affected territories.
