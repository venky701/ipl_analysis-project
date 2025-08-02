import pandas as pd
import sqlite3
import matplotlib.pyplot as plt
import seaborn as sns
import os
import logging
import time
from PIL import Image

# ========== Setup ==========
os.makedirs("output", exist_ok=True)
os.makedirs("logs", exist_ok=True)

logging.basicConfig(filename='logs/app.log',
                    level=logging.INFO,
                    format='%(asctime)s - %(levelname)s - %(message)s')

# Delay before next input prompt (after closing plot)
PROMPT_DELAY = 2  # in seconds

# ========== Custom Exceptions ==========
class DataLoadError(Exception):
    pass

class MenuOptionError(Exception):
    pass

# ========== Helper Functions ==========

def load_data():
    try:
        conn = sqlite3.connect("ipl.db")
        matches = pd.read_csv("matches.csv")
        deliveries = pd.read_csv("deliveries.csv")
        matches.to_sql("matches", conn, if_exists="replace", index=False)
        deliveries.to_sql("deliveries", conn, if_exists="replace", index=False)
        logging.info("CSV data loaded into database successfully.")
        return conn
    except Exception as e:
        logging.error("Failed to load data: %s", str(e))
        raise DataLoadError("Could not load CSV data into the database.")

def export_csv(df, filename):
    path = f"output/{filename}.csv"
    df.to_csv(path, index=False)
    print(f"✅ Output saved to {path}")
    logging.info("Exported CSV: %s", path)

def save_and_show_plot(fig, filename, title=None):
    """
    Saves the plot and displays it until the user closes it.
    """
    path = f"output/{filename}.png"
    fig.tight_layout()
    fig.savefig(path)
    logging.info("Saved plot: %s", path)
    print(f"✅ Plot saved to {path}")

    fig.canvas.manager.set_window_title(title or filename)
    plt.show()  # blocking - waits until user closes window
    plt.close(fig)

def plot_bar(df, x, y, title, filename):
    if x not in df.columns or y not in df.columns:
        logging.warning(f"Cannot plot. Column '{x}' or '{y}' not in DataFrame for '{filename}'")
        return
    fig, ax = plt.subplots(figsize=(10, 5))
    sns.barplot(x=x, y=y, data=df, palette="muted", ax=ax)
    ax.set_title(title)
    ax.set_xlabel(x)
    ax.set_ylabel(y)
    ax.set_xticklabels(ax.get_xticklabels(), rotation=45)
    save_and_show_plot(fig, filename, title=title)

# ========== Analysis Functions ==========

def team_wise_performance(conn):
    query = """
    SELECT winner AS team, COUNT(*) AS wins
    FROM matches
    WHERE winner IS NOT NULL
    GROUP BY winner
    ORDER BY wins DESC
    """
    df = pd.read_sql_query(query, conn)
    export_csv(df, "team_wise_wins")
    plot_bar(df, "team", "wins", "Total Wins by Team", "team_wise_wins")

def season_wise_performance(conn):
    query = """
    SELECT season, winner AS team, COUNT(*) AS wins
    FROM matches
    WHERE winner IS NOT NULL
    GROUP BY season, winner
    ORDER BY season, wins DESC
    """
    df = pd.read_sql_query(query, conn)
    export_csv(df, "season_wise_performance")
    pivot_df = df.pivot(index="season", columns="team", values="wins").fillna(0).astype(int)
    fig = pivot_df.plot(kind="bar", stacked=True, figsize=(12, 6)).get_figure()
    plt.title("Wins by Team per Season")
    plt.ylabel("Wins")
    plt.xticks(rotation=45)
    save_and_show_plot(fig, "season_wise_performance", title="Wins by Team per Season")

def toss_win_match_win_ratio(conn):
    query = """
    SELECT toss_winner, COUNT(*) AS toss_wins,
           SUM(CASE WHEN toss_winner = winner THEN 1 ELSE 0 END) AS match_wins_after_toss
    FROM matches
    GROUP BY toss_winner
    """
    df = pd.read_sql_query(query, conn)
    df['conversion_rate'] = round(df['match_wins_after_toss'] / df['toss_wins'] * 100, 2)
    export_csv(df, "toss_vs_match_wins")
    plot_bar(df, "toss_winner", "conversion_rate", "Toss to Match Win Conversion Rate (%)", "toss_vs_match_wins")

def top_batsmen(conn):
    query = """
    SELECT batsman, SUM(batsman_runs) AS total_runs
    FROM deliveries
    GROUP BY batsman
    ORDER BY total_runs DESC
    LIMIT 10
    """
    df = pd.read_sql_query(query, conn)
    export_csv(df, "top_10_batsmen")
    plot_bar(df, "batsman", "total_runs", "Top 10 Batsmen", "top_batsmen")

def top_bowlers(conn):
    query = """
    SELECT bowler, COUNT(*) AS wickets
    FROM deliveries
    WHERE dismissal_kind IN ('caught', 'bowled', 'lbw', 'caught and bowled', 'stumped', 'hit wicket')
    GROUP BY bowler
    ORDER BY wickets DESC
    LIMIT 10
    """
    df = pd.read_sql_query(query, conn)
    export_csv(df, "top_10_bowlers")
    plot_bar(df, "bowler", "wickets", "Top 10 Bowlers", "top_bowlers")

def most_mom_awards(conn):
    query = """
    SELECT player_of_match, COUNT(*) as awards
    FROM matches
    GROUP BY player_of_match
    ORDER BY awards DESC
    LIMIT 10
    """
    df = pd.read_sql_query(query, conn)
    export_csv(df, "top_mom_awards")
    plot_bar(df, "player_of_match", "awards", "Most Player of the Match Awards", "top_mom_awards")

def matches_per_season(conn):
    query = """
    SELECT season, COUNT(*) AS total_matches
    FROM matches
    GROUP BY season
    ORDER BY season
    """
    df = pd.read_sql_query(query, conn)
    export_csv(df, "matches_per_season")
    plot_bar(df, "season", "total_matches", "Matches Per Season", "matches_per_season")

def matches_per_venue(conn):
    query = """
    SELECT venue, COUNT(*) AS total_matches
    FROM matches
    GROUP BY venue
    ORDER BY total_matches DESC
    """
    df = pd.read_sql_query(query, conn)
    export_csv(df, "matches_per_venue")
    plot_bar(df.head(15), "venue", "total_matches", "Top 15 Venues by Matches", "matches_per_venue")

def strike_rate_top_batsmen(conn):
    query = """
    SELECT batsman, 
           COUNT(*) AS balls_faced, 
           SUM(batsman_runs) AS runs,
           ROUND(SUM(batsman_runs)*100.0/COUNT(*), 2) AS strike_rate
    FROM deliveries
    GROUP BY batsman
    HAVING COUNT(*) >= 200
    ORDER BY strike_rate DESC
    LIMIT 10
    """
    df = pd.read_sql_query(query, conn)
    export_csv(df, "top_strike_rate_batsmen")
    plot_bar(df, "batsman", "strike_rate", "Top Strike Rates (min 200 balls)", "top_strike_rate_batsmen")

def economy_top_bowlers(conn):
    query = """
    SELECT bowler,
           COUNT(*) AS balls_bowled,
           SUM(total_runs) AS runs_conceded,
           ROUND(SUM(total_runs)*6.0/COUNT(*), 2) AS economy
    FROM deliveries
    GROUP BY bowler
    HAVING balls_bowled >= 300
    ORDER BY economy ASC
    LIMIT 10
    """
    df = pd.read_sql_query(query, conn)
    export_csv(df, "top_economy_bowlers")
    plot_bar(df, "bowler", "economy", "Top Economy Bowlers (min 300 balls)", "top_economy_bowlers")

def view_saved_visualizations(conn=None):
    try:
        images = [file for file in os.listdir("output") if file.endswith(".png")]
        if not images:
            print("⚠️ No visualizations found.")
            return

        print("\n🖼️ Available Visualizations:")
        for idx, img in enumerate(images, 1):
            print(f"{idx}. {img}")

        choice = input("Enter the number of the image to open (0 to cancel): ").strip()
        if choice == '0':
            return

        index = int(choice) - 1
        if index < 0 or index >= len(images):
            print("❌ Invalid selection.")
            return

        img_path = os.path.join("output", images[index])
        img = Image.open(img_path)
        img.show()

    except Exception as e:
        logging.error("Error in view_saved_visualizations: %s", str(e))
        print("❌ Unable to open image.")

# ========== Main Menu ==========
def main():
    try:
        conn = load_data()

        options = {
            '1': ("Team-wise Performance", team_wise_performance),
            '2': ("Season-wise Performance", season_wise_performance),
            '3': ("Toss vs Match Wins", toss_win_match_win_ratio),
            '4': ("Top 10 Batsmen", top_batsmen),
            '5': ("Top 10 Bowlers", top_bowlers),
            '6': ("Top MoM Awards", most_mom_awards),
            '7': ("Matches per Season", matches_per_season),
            '8': ("Matches per Venue", matches_per_venue),
            '9': ("Top Strike Rate Batsmen", strike_rate_top_batsmen),
            '10': ("Top Economy Bowlers", economy_top_bowlers),
            '11': ("View Saved Visualizations", view_saved_visualizations)
        }

        while True:
            print("\n📊 IPL Team Performance Analysis Menu")
            for key, (desc, _) in options.items():
                print(f"{key}. {desc}")
            print("0. Exit")

            choice = input("Enter your choice: ").strip()
            if choice == '0':
                print("👋 Exiting.")
                break
            elif choice in options:
                print(f"Running: {options[choice][0]}")
                options[choice][1](conn)
                print(f"⏳ Waiting {PROMPT_DELAY} seconds before next input...")
                time.sleep(PROMPT_DELAY)
            else:
                raise MenuOptionError("Invalid menu choice. Try again.")

    except DataLoadError as e:
        print("❌ Error loading data:", e)
    except MenuOptionError as e:
        print("❌ Menu selection error:", e)
    except Exception as e:
        logging.exception("Unexpected error occurred.")
        print("❌ Unexpected error occurred. Check logs for details.")

# Entry Point
if __name__ == "__main__":
    main()
