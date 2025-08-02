# setup_and_test_ipl.py
import sqlite3
import pandas as pd
import os
import matplotlib.pyplot as plt

DB_PATH = "ipl.db"
OUTPUT_DIR = "output"

# Ensure output directory exists
os.makedirs(OUTPUT_DIR, exist_ok=True)

def generate_outputs():
    conn = sqlite3.connect(DB_PATH)

    # TEAM-WISE OVERALL STATUS
    query_team = """
    SELECT winner AS team, COUNT(*) AS total_wins
    FROM matches
    WHERE winner IS NOT NULL
    GROUP BY winner
    ORDER BY total_wins DESC;
    """
    df_team = pd.read_sql_query(query_team, conn)
    df_team.to_csv(f"{OUTPUT_DIR}/team_wise_overall_status.csv", index=False)

    # SEASON-WISE PERFORMANCE
    query_season = """
    SELECT season, winner AS team, COUNT(*) AS wins
    FROM matches
    WHERE winner IS NOT NULL
    GROUP BY season, winner
    ORDER BY season, wins DESC;
    """
    df_season = pd.read_sql_query(query_season, conn)
    df_season.to_csv(f"{OUTPUT_DIR}/season_wise_performance.csv", index=False)

    # PLOT TEAM-WISE WINS
    plt.figure(figsize=(10, 6))
    plt.bar(df_team['team'], df_team['total_wins'], color='skyblue')
    plt.xticks(rotation=45, ha='right')
    plt.title('Team Wise Wins in IPL')
    plt.xlabel('Team')
    plt.ylabel('Total Wins')
    plt.tight_layout()
    plt.savefig(f"{OUTPUT_DIR}/team_wise_wins.png")
    plt.close()

    conn.close()


# =================== TESTS ====================

def test_db_exists():
    assert os.path.exists(DB_PATH), "❌ Database file 'ipl.db' not found."

def test_tables_exist():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
    tables = [row[0] for row in cursor.fetchall()]
    conn.close()
    assert "matches" in tables and "deliveries" in tables, "❌ Required tables 'matches' or 'deliveries' not found."

def test_team_wise_output():
    file_path = f"{OUTPUT_DIR}/team_wise_overall_status.csv"
    assert os.path.exists(file_path), f"❌ File not found: {file_path}"
    
    df = pd.read_csv(file_path)
    assert not df.empty, "❌ Team-wise report is empty."
    assert "team" in df.columns and "total_wins" in df.columns, "❌ Expected columns 'team' and 'total_wins' missing."

def test_season_wise_output():
    file_path = f"{OUTPUT_DIR}/season_wise_performance.csv"
    assert os.path.exists(file_path), f"❌ File not found: {file_path}"

    df = pd.read_csv(file_path)
    cols = [col.lower() for col in df.columns]
    assert 'season' in cols and 'wins' in cols, "❌ Expected columns 'season' and 'wins' missing."

def test_plot_created():
    image_path = f"{OUTPUT_DIR}/team_wise_wins.png"
    assert os.path.exists(image_path), f"❌ Plot image not found: {image_path}"


# ============== RUN SETUP + TESTS ==============

if __name__ == "__main__":
    print("▶ Generating output files...")
    generate_outputs()

    print("▶ Running tests...\n")

    test_db_exists()
    print("✅ test_db_exists passed")

    test_tables_exist()
    print("✅ test_tables_exist passed")

    test_team_wise_output()
    print("✅ test_team_wise_output passed")

    test_season_wise_output()
    print("✅ test_season_wise_output passed")

    test_plot_created()
    print("✅ test_plot_created passed")

    print("\n🎉 All tests passed successfully!")
