"""Official incident histories that providers publish as JSON on their own status pages."""
from __future__ import annotations

from collections import Counter

from fetch import Item, fetch

FEEDS = dict(
    google_cloud="https://status.cloud.google.com/incidents.json",
    google_workspace="https://www.google.com/appsstatus/dashboard/incidents.json",
    **{name: f"https://{host}/api/v2/incidents.json" for name, host in dict(
        cloudflare="www.cloudflarestatus.com", github="www.githubstatus.com", snowflake="status.snowflake.com", confluent="status.confluent.cloud",
        mongodb="status.mongodb.com", dbt_cloud="status.getdbt.com", fivetran="status.fivetran.com", astronomer="status.astronomer.io", datadog_us1="status.datadoghq.com",
        elastic="status.elastic.co", circleci="status.circleci.com", twilio="status.twilio.com", dropbox="status.dropbox.com", atlassian="jira-software.status.atlassian.com",
        reddit="www.redditstatus.com", discord="discordstatus.com", digitalocean="status.digitalocean.com", linode="status.linode.com", newrelic="status.newrelic.com",
        segment="status.segment.com", airbyte="status.airbyte.com", influxdata="status.influxdata.com", pagerduty="status.pagerduty.com", vercel="www.vercel-status.com",
        netlify="www.netlifystatus.com", render="status.render.com", planetscale="www.planetscalestatus.com", cockroach="status.cockroachlabs.cloud", redis="status.redis.io",
        npm="status.npmjs.org", pypi="status.python.org", openai="status.openai.com", anthropic="status.anthropic.com", stripe="www.stripestatus.com", shopify="www.shopifystatus.com",
        fastly="www.fastlystatus.com", box="status.box.com", zoom="www.zoomstatus.com", hashicorp="status.hashicorp.com", launchdarkly="status.launchdarkly.com",
        sentry="status.sentry.io", clickhouse="status.clickhouse.com", singlestore="status.singlestore.com", census="status.getcensus.com", hightouch="status.hightouch.io",
        monte_carlo="status.getmontecarlo.com", hex="status.hex.tech", mode="status.mode.com", prefect="status.prefect.io", dagster="status.dagster.cloud").items()})


def main() -> None:
    rows = fetch([Item(f"status:{name}", url, f"sources/documentation/status/{name}.json", "status_feed", "published for public use; no licence stated") for name, url in FEEDS.items()], retry_failed=True)
    for r in rows.values():
        print(f"{r.status:9} {r.bytes:>9} {r.id} {r.reason}")
    print(Counter(r.status for r in rows.values()))


if __name__ == "__main__":
    main()
