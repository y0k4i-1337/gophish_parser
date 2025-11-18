#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import datetime
import ipaddress
import json
from argparse import ArgumentParser
from datetime import datetime
from typing import Any, Dict, List

import matplotlib.pyplot as plt
import pandas as pd
import pytz
import seaborn as sns

from localization import get_translator
from matplotlib import font_manager

pd.options.mode.copy_on_write = True
sns.set_theme(style="darkgrid")
sns.set_palette("rocket")
# Path to your Figtree TTF file
font_manager.fontManager.addfont("fonts/figtree/Figtree-VariableFont_wght.ttf")
plt.rcParams["font.family"] = "Figtree"


class GophishParser:
    def __init__(self, events_file: str, timezone: str = "UTC", lang: str = "en"):
        self.events_file = events_file
        self.timezone = timezone
        self.lang = lang
        self.translator = get_translator(lang)
        self.df = self.load_events()

    def load_events(self) -> pd.DataFrame:
        df_events = pd.read_csv(self.events_file)
        if "email" not in df_events.columns:
            raise ValueError("Events file must contain an 'email' column.")
        # Normalize email column to lowercase
        df_events["email"] = df_events["email"].str.lower()
        return df_events

    def parse_positions(self, positions_file: str) -> pd.DataFrame:
        df_positions = pd.read_csv(positions_file)
        # Ensure 'email' column exists (case insensitive)
        df_positions.columns = [col.lower() for col in df_positions.columns]
        if "email" not in df_positions.columns:
            raise ValueError("Positions file must contain an 'email' column.")
        # Ensure 'position' column exists
        if "position" not in df_positions.columns:
            raise ValueError("Positions file must contain a 'position' column.")
        df_positions = df_positions[["email", "position"]]
        # Normalize email column to lowercase
        df_positions["email"] = df_positions["email"].str.lower()

        return df_positions

    def get_email_sent(self) -> pd.DataFrame:
        df_sent = self.df[self.df["message"] == "Email Sent"]
        if len(df_sent) == 0:
            # return an empty dataframe with email column
            return pd.DataFrame(columns=["email", "time"])
        return df_sent[["email", "time"]]

    def get_email_opened(self, blacklist_file: str | None = None) -> pd.DataFrame:
        df_opened = self.df[self.df["message"] == "Email Opened"]
        if len(df_opened) == 0:
            # return an empty dataframe with email column
            return pd.DataFrame(columns=["email"])

        if blacklist_file:
            with open(blacklist_file, "r", encoding="utf-8") as f:
                blacklist = f.read().splitlines()
                # separate IPs and CIDRs
                blacklist_ips = [line for line in blacklist if "/" not in line]
                blacklist_cidrs = [line for line in blacklist if "/" in line]

                if "details" in df_opened.columns:
                    df_opened["ip_address"] = df_opened["details"].apply(
                        self._extract_ip
                    )

                    df_opened_filtered = df_opened[
                        ~df_opened["ip_address"].apply(
                            self._is_known_bot, args=(blacklist_ips, blacklist_cidrs)
                        )
                    ]
                    return df_opened_filtered[["email"]].drop_duplicates(
                        subset=["email"]
                    )
        return df_opened[["email"]].drop_duplicates(subset=["email"])

    def get_clicked_link(self, blacklist_file: str | None = None) -> pd.DataFrame:
        df_clicked = self.df[self.df["message"] == "Clicked Link"]
        if len(df_clicked) == 0:
            # return an empty dataframe with email column
            return pd.DataFrame(columns=["email", "time"])
        if blacklist_file:
            with open(blacklist_file, "r", encoding="utf-8") as f:
                blacklist = f.read().splitlines()
                # separate IPs and CIDRs
                blacklist_ips = [line for line in blacklist if "/" not in line]
                blacklist_cidrs = [line for line in blacklist if "/" in line]

                df_clicked["ip_address"] = df_clicked["details"].apply(self._extract_ip)

                df_clicked_filtered = df_clicked[
                    ~df_clicked["ip_address"].apply(
                        self._is_known_bot, args=(blacklist_ips, blacklist_cidrs)
                    )
                ]
                return df_clicked_filtered[["email", "time"]].drop_duplicates(
                    subset=["email"]
                )
        return df_clicked[["email", "time"]].drop_duplicates(subset=["email"])

    def get_captured_session(self) -> pd.DataFrame:
        df_session = self.df[self.df["message"] == "Submitted Data"][["email", "time"]]
        # create empty dataframe if no captured sessions
        if len(df_session) == 0:
            df_session = pd.DataFrame(columns=["email", "time"])
        return df_session.drop_duplicates(subset=["email"])

    def get_submitted_data(self, additional_data: str | None = None) -> pd.DataFrame:
        df_submitted = self.df[self.df["message"] == "Submitted Data"][["email"]]
        # create empty dataframe if no submissions
        if len(df_submitted) == 0:
            df_submitted = pd.DataFrame(columns=["email"])
        if additional_data:
            df_additional = pd.read_csv(additional_data)
            # Lowercase columns
            df_additional.columns = [col.lower() for col in df_additional.columns]
            if "email" not in df_additional.columns:
                raise ValueError("Additional data file must contain an 'email' column.")
            # Normalize email column to lowercase
            df_additional["email"] = df_additional["email"].str.lower()
            df_submitted = pd.concat([df_submitted, df_additional[["email"]]], axis=0)
        return df_submitted.drop_duplicates(subset=["email"])

    def get_counts_by_event(
        self, blacklist_file: str | None = None, additional_data: str | None = None
    ) -> Dict[str, int]:
        counts = {
            "total_emails_sent": len(self.get_email_sent()),
            "total_emails_opened": len(
                self.get_email_opened(blacklist_file=blacklist_file)
            ),
            "total_clicks": len(self.get_clicked_link(blacklist_file=blacklist_file)),
            "total_submissions": len(
                self.get_submitted_data(additional_data=additional_data)
            ),
            "total_captured_sessions": len(self.get_captured_session()),
        }
        counts["total_emails_opened"] = max(
            counts["total_emails_opened"], counts["total_clicks"]
        )

        return counts

    def gophish_donut(
        self, ax: plt.Axes, total: int, count: int, label: str, color="#525252"
    ):
        pct = count / total if total > 0 else 0

        # ---- Style parameters Gophish-like ----
        ring_width = 0.23
        bg_color = "#e6e6e6"  # gray background circle
        # border_color = "#d0d0d0"  # subtle outer border
        shadow_color = "white"  # inner "shadow"

        # ---- Outer border ring ----
        # ax.pie([1], radius=1.05, colors=[border_color])

        # ---- Background circle (gray ring) ----
        ax.pie([1], radius=1.0, colors=[bg_color])

        # ---- Filled portion ----
        ax.pie(
            [pct, 1 - pct],
            radius=1.0,
            colors=[color, "none"],
            startangle=90,
            counterclock=False,
            wedgeprops=dict(width=ring_width, edgecolor="white"),
        )

        # ---- Inner shadow donut ----
        ax.pie([1], radius=1.0 - ring_width, colors=[shadow_color])

        # ---- Center text (value + percentage) ----
        ax.text(
            0,
            0,
            f"{count}\n{pct*100:.1f}%",
            ha="center",
            va="center",
            fontsize=15,
            color="#333",
        )

        # ---- Title label (above donut) ----
        ax.set_title(label, fontsize=18, pad=10, color="#555")

        ax.set(aspect="equal")
        ax.axis("off")

    def plot_results(
        self, counts: Dict[str, int], show: bool = False, output_prefix: str = ""
    ):
        events = [
            self.translator.t("email_sent"),
            self.translator.t("email_opened"),
            self.translator.t("clicked_link"),
            self.translator.t("submitted_data"),
            self.translator.t("captured_session"),
        ]
        values = [
            counts["total_emails_sent"],
            counts["total_emails_opened"],
            counts["total_clicks"],
            counts["total_submissions"],
            counts["total_captured_sessions"],
        ]
        colors = ["#1cbba0", "#fbbe3f", "#f59b19", "#f25951", "#ad20c6"]
        fig, axs = plt.subplots(1, 5, figsize=(18, 4))

        fig.suptitle("")

        for ax, event, value, color in zip(axs, events, values, colors):
            self.gophish_donut(ax, values[0], value, event, color)

        plt.tight_layout()

        if show:
            plt.show()
        else:
            if output_prefix and output_prefix != "":
                plt.savefig(f"{output_prefix}_results_by_event.png", dpi=300)
            else:
                plt.savefig("results_by_event.png", dpi=300)

        return fig

    def plot_results_by_position(
        self,
        positions_file: str,
        additional_data: str | None = None,
        show: bool = False,
        output_prefix: str = "",
        palette: str = "rocket",
    ):
        df_positions = self.parse_positions(positions_file)
        df_submitted = self.get_submitted_data(additional_data=additional_data)
        df_merged = pd.merge(df_submitted, df_positions, on="email", how="left")
        # fill NaN positions with "N/A"
        df_merged["position"] = df_merged["position"].fillna("N/A")
        # filter unique values by email
        df_merged = df_merged.drop_duplicates(subset=["email"])
        # group by position and count unique emails
        counts_by_position = (
            df_merged.groupby("position")["email"].nunique().reset_index()
        )
        counts_by_position.columns = [
            self.translator.t("position"),
            self.translator.t("unique_submissions"),
        ]
        # sort by unique_submissions descending
        counts_by_position = counts_by_position.sort_values(
            by=self.translator.t("unique_submissions"), ascending=False
        )

        fig = plt.figure(figsize=(10, 6))
        ax = sns.barplot(
            data=counts_by_position,
            x=self.translator.t("unique_submissions"),
            y=self.translator.t("position"),
            hue=self.translator.t("position"),
            palette=palette,
            legend=False,
        )
        # change fontsize of ticks
        ax.tick_params(axis="x", labelsize=10)
        ax.tick_params(axis="y", labelsize=10)

        plt.title(
            self.translator.t("unique_submissions_by_position"), fontsize=12, pad=10
        )
        plt.xlabel(self.translator.t("unique_submissions"), fontsize=8)
        plt.ylabel(self.translator.t("position"), fontsize=8)
        plt.tight_layout()
        if show:
            plt.show()
        else:
            if output_prefix and output_prefix != "":
                plt.savefig(f"{output_prefix}_results_by_position.png", dpi=300)
            else:
                plt.savefig("results_by_position.png", dpi=300)
        return fig

    def get_milestones_timeline(
        self, blacklist_file: str | None = None
    ) -> Dict[str, str]:
        milestones = {}
        # Get time from first and last email sent
        df_sent = self.get_email_sent()
        first_timestamp = df_sent["time"].min()
        last_timestamp = df_sent["time"].max()
        dt_first = datetime.fromisoformat(
            first_timestamp.replace("Z", "+00:00")
        ).astimezone(pytz.UTC)
        dt_last = datetime.fromisoformat(
            last_timestamp.replace("Z", "+00:00")
        ).astimezone(pytz.UTC)
        tz = pytz.timezone(self.timezone)
        dt_first_tz = dt_first.astimezone(tz)
        dt_last_tz = dt_last.astimezone(tz)
        elapsed_email_sent = dt_last_tz - dt_first_tz
        milestones["first_email_sent_at"] = dt_first_tz.strftime("%Y-%m-%d %H:%M:%S %Z")
        milestones["last_email_sent_at"] = dt_last_tz.strftime("%Y-%m-%d %H:%M:%S %Z")
        milestones["elapsed_time_between_first_and_last_email_sent"] = str(
            elapsed_email_sent
        )

        # get last event (click or submission) timestamp
        df_clicked = self.get_clicked_link(blacklist_file=blacklist_file)
        df_session = self.get_captured_session()
        last_event_time = None
        if not df_clicked.empty:
            last_clicked_time = df_clicked["time"].max()
            dt_last_clicked = datetime.fromisoformat(
                last_clicked_time.replace("Z", "+00:00")
            ).astimezone(pytz.UTC)
            last_event_time = dt_last_clicked
        if not df_session.empty:
            last_session_time = df_session["time"].max()
            dt_last_session = datetime.fromisoformat(
                last_session_time.replace("Z", "+00:00")
            ).astimezone(pytz.UTC)
            if last_event_time is None or dt_last_session > last_event_time:
                last_event_time = dt_last_session
        if last_event_time:
            last_event_time_tz = last_event_time.astimezone(tz)
            elapsed_time_to_last_event = last_event_time_tz - dt_first_tz
            if self.lang == "pt":
                elapsed_time_to_last_event = (
                    str(elapsed_time_to_last_event)
                    .replace("days", "dias")
                    .replace("day", "dia")
                )
            elif self.lang == "es":
                elapsed_time_to_last_event = (
                    str(elapsed_time_to_last_event)
                    .replace("days", "días")
                    .replace("day", "día")
                )
            milestones["last_event_time"] = last_event_time_tz.strftime(
                "%Y-%m-%d %H:%M:%S %Z"
            )
            milestones["elapsed_time_between_first_email_and_last_event"] = str(
                elapsed_time_to_last_event
            )
        return milestones

    def print_summary_report(
        self, counts: Dict[str, int], additional_data: str | None = None
    ):
        print("\n" + "=" * 30)
        print(self.translator.t("summary_report"))
        print("=" * 30)
        milestones = self.get_milestones_timeline()
        for key, value in milestones.items():
            print(f"{self.translator.t(key):55}: {value}")

        print("-" * 30)

        for event, count in counts.items():
            print(
                f"{self.translator.t(event):30}: {count:3} ({count / counts['total_emails_sent'] * 100:.2f}%)"
            )

        print("-" * 30)

        # Print users who submitted data
        df_submitted = self.get_submitted_data(additional_data=additional_data)
        if not df_submitted.empty:
            print(self.translator.t("user_submitted_data") + ":")
            print("-" * 30)
            for email in df_submitted["email"].sort_values().tolist():
                print(f" - {email}")

    def _extract_ip(self, details: str) -> Any:
        try:
            details_json = json.loads(details)
            browser = details_json.get("browser", None)
            ip_address = browser.get("address", None) if browser else None
            return ip_address
        except json.JSONDecodeError:
            print("JSON decode error for details:", details)
            return None
        # Handle case where details is not a string (absent or malformed)
        except TypeError:
            return None

    def _is_known_bot(
        self, ip: str, known_bots_ips: list[str] = [], known_bots_cidrs: list[str] = []
    ):
        if ip in known_bots_ips:
            return True
        for cidr in known_bots_cidrs:
            try:
                if ipaddress.ip_address(ip) in ipaddress.ip_network(cidr):
                    return True
            except ValueError:
                continue
        return False


if __name__ == "__main__":
    parser = ArgumentParser(description="Parse Gophish events CSV file")
    # Command sub-commands
    subparsers = parser.add_subparsers(help="sub-command help")

    # Create the parser for the "timezones" command
    timezones_parser = subparsers.add_parser(
        "timezones", help="List available timezones"
    )
    timezones_parser.set_defaults(
        func=lambda args: print("\n".join(pytz.all_timezones))
    )

    # Create the parser for the "parse" command
    parse_parser = subparsers.add_parser("parse", help="Parse events file")

    parse_parser.add_argument("events_file", help="Path to the events CSV file")
    parse_parser.add_argument(
        "--lang",
        default="en",
        choices=["en", "pt", "es"],
        help="Language for localization (default: en)",
    )
    parse_parser.add_argument(
        "--tz", default="UTC", help="Timezone for date/time display (default: UTC)"
    )
    parse_parser.add_argument("-b", "--blacklist", help="Path to bot IP blacklist file")
    parse_parser.add_argument(
        "-a",
        "--additional-data",
        help="Path to additional data with emails to include as submitted data",
    )
    parse_parser.add_argument(
        "-p",
        "--positions-file",
        help="Path to positions CSV file with email and position columns",
    )
    parse_parser.add_argument(
        "-o", "--output-prefix", help="Output prefix for generated files"
    )
    args = parser.parse_args()

    # Execute the appropriate command
    if hasattr(args, "func"):
        args.func(args)
    else:
        gophish_parser = GophishParser(
            args.events_file, timezone=args.tz, lang=args.lang
        )

        counts = gophish_parser.get_counts_by_event(
            args.blacklist, args.additional_data
        )
        gophish_parser.plot_results(
            counts, show=False, output_prefix=args.output_prefix
        )
        if args.positions_file:
            gophish_parser.plot_results_by_position(
                args.positions_file,
                additional_data=args.additional_data,
                show=False,
                output_prefix=args.output_prefix,
            )

        gophish_parser.print_summary_report(
            counts, additional_data=args.additional_data
        )
