"""PySpark feature job (Serverless Spark batch).

Reads raw.video_snapshots, keeps the latest snapshot per video, derives features,
writes features.video_features. Run with the spark-bigquery connector.
"""
import sys

from pyspark.sql import SparkSession, Window
from pyspark.sql import functions as F

TOPICS = {
    "gta6": r"gta\s*6|gta vi",
    "gta5": r"gta\s*5|gta v\b",
    "mario": r"mario|nintendo",
    "pacman": r"pac-?man",
}
HOOKS = {
    "question": r"\?",
    "versus": r"\bvs\.?\b|versus|x\s",
    "secret": r"segredo|secret|ninguém|nobody|escondid",
    "number": r"\d",
}


def main(project: str, temp_bucket: str) -> None:
    spark = SparkSession.builder.appName("lacuna-features").getOrCreate()
    spark.conf.set("temporaryGcsBucket", temp_bucket)
    raw = spark.read.format("bigquery").load(f"{project}.raw.video_snapshots")

    w = Window.partitionBy("video_id").orderBy(F.col("snapshot_date").desc())
    latest = raw.withColumn("rn", F.row_number().over(w)).filter("rn = 1").drop("rn")

    t = F.lower(F.col("title"))
    topic = F.lit("other")
    for name, rx in reversed(list(TOPICS.items())):
        topic = F.when(t.rlike(rx), F.lit(name)).otherwise(topic)
    hook = F.lit("plain")
    for name, rx in reversed(list(HOOKS.items())):
        hook = F.when(t.rlike(rx), F.lit(name)).otherwise(hook)

    feats = latest.select(
        "video_id", "channel_id", "is_own_channel", "published_at", "is_short", "title",
        F.when(F.col("duration_s") <= 30, "<=30s").when(F.col("duration_s") <= 60, "31-60s")
         .when(F.col("duration_s") <= 180, "61-180s").when(F.col("duration_s") <= 600, "3-10min")
         .otherwise(">10min").alias("duration_bucket"),
        F.hour(F.from_utc_timestamp("published_at", "America/Sao_Paulo")).alias("publish_hour"),
        F.datediff(F.col("snapshot_date"), F.to_date("published_at")).alias("age_days"),
        F.length("title").alias("title_len"),
        F.col("title").rlike(r"\d").alias("title_has_number"),
        F.col("title").contains("?").alias("title_has_question"),
        topic.alias("topic"),
        hook.alias("hook_type"),
    )
    (feats.write.format("bigquery").mode("overwrite")
        .save(f"{project}.features.video_features"))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
