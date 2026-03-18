import statsapi
from datetime import date, timedelta
import praw
import re

import config # this is where I store the PRAW credentials

def get_latest_scores(num_days=4):
    scores = []
    for x in range(num_days):
        today = (date.today() - timedelta(days=x)).strftime("%Y-%m-%d")
        team_id = 110
        schedule_data = statsapi.schedule(date=today, team=team_id)

        #text_template = f"Game ID: {game['game_id']} \n" \
        #                f"Date: {game['game_date']} " \
        #                f"{game['home_name']} ({game['home_score']}) :: " \
        #                f"{game['away_name']} ({game['away_score']}) :: " \

        if schedule_data:
            for game in schedule_data:
                #print(f"Game ID: {game['game_id']}")
                print(f"Date: {game['game_date']}",
                      f"{game['home_name']} ({game['home_score']})", "::",
                      f"{game['away_name']} ({game['away_score']})")
                #print("-" * 20)

                text_template = f"Date: {game['game_date']} " \
                                f"{game['home_name']} ({game['home_score']}) :: " \
                                f"{game['away_name']} ({game['away_score']}) :: "

                scores.append(text_template)
        else:
            print(f"No games found for team ID {team_id} on {today}.")
            #print("-" * 20)
            #scores.append(f"No games found for team ID {team_id} on {today}.")
    print('-' * 20)
    return scores

def get_latest_reddit_links(num_days):
    r = praw.Reddit(
        client_id=config.client_id,
        client_secret=config.client_secret,
        user_agent=config.user_agent,
    )

    subreddit_name = "orioles"  # Replace with the subreddit you want to monitor
    target_flair_text = "Lucky Guess"  # Replace with the specific flair text you're looking for

    subreddit = r.subreddit(subreddit_name)
    flaired_posts = []
    lucky_guess_links = []

    for submission in subreddit.new(limit=100):
        if submission.link_flair_text == target_flair_text:
            flaired_posts.append(submission)

    print(f"Found {len(flaired_posts)} new posts with flair'{target_flair_text}':")
    for post in flaired_posts[:num_days]:
        link_text = post.permalink.split('/')[4]
        print(f"- {post.title} - {link_text}")
        lucky_guess_links.append(f"{post.title} - {link_text}")

    return lucky_guess_links

def extract_reddit_game_info(item):
    pattern = r'(\d{1,2}/\d{1,2}) :: .+? - ([a-zA-Z0-9]{7})'
    match = re.search(pattern, item)

    if match:
        date = match.group(1)
        code = match.group(2)
        return {"date": date, "code": code}
    else:
        return None


def extract_mlb_game_info(target_date, games_list):
    # Convert "MM/DD" to "-MM-DD" to cleanly match the "YYYY-MM-DD" format in your strings
    date_pattern = "-" + target_date.replace("/", "-")

    for game in games_list:
        # Find the game that matches the requested date
        if date_pattern in game:
            # Split the string by the '::' delimiter
            parts = game.split("::")

            teams = []
            # We only need to evaluate the first two segments which contain team info
            for part in parts[:2]:
                # Regex looks for characters (team name) followed by digits inside parentheses (score)
                match = re.search(r"(.*?)\s*\((\d+)\)", part.strip())
                if match:
                    team_name = match.group(1).strip()
                    # If this is the first segment, strip out the 'Date: YYYY-MM-DD ' prefix
                    team_name = re.sub(r"^Date:\s*\d{4}-\d{2}-\d{2}\s*", "",
                                       team_name)
                    score = int(match.group(2))

                    teams.append({'name': team_name, 'score': score})

            # Ensure we successfully parsed both teams before calculating the winner
            if len(teams) == 2:
                # Sort the teams by score in descending order
                teams.sort(key=lambda x: x['score'], reverse=True)

                winner = teams[0]
                loser = teams[1]

                # Split the winning team's name by spaces and grab the last item
                winner_last_word = winner['name'].split()[-1]

                return {
                    'score': [winner['score'], loser['score']],
                    'winner': winner_last_word
                }

    # Return None if the date isn't found in the list
    return None
