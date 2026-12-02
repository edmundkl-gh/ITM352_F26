# Assignment 4 (Final Project)
# Group: Coleman, Dominic, and Edmund
# Date: November 28, 2026
# Main file that runs the Flask application for the Riot API project.

from display import create_app


app = create_app()


if __name__ == "__main__":
    app.run(debug=True)