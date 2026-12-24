from flask import Flask, render_template, Response, jsonify

from detection.stream import detector

app = Flask(__name__)


@app.route("/")
def home():
    return render_template("home.html")


@app.route("/dashboard")
def dashboard():
    return render_template("dashboard.html")


@app.route("/about")
def about():
    return render_template("about.html")


@app.route("/video_feed")
def video_feed():
    """MJPEG stream of the parking video with detection overlays drawn
    by the original, unmodified detection logic in detection/utilis.py."""
    return Response(detector.frame_generator(),
                     mimetype="multipart/x-mixed-replace; boundary=frame")


@app.route("/api/stats")
def api_stats():
    """Live slot counts for the dashboard cards (polled by JS)."""
    return jsonify(detector.get_stats())


if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000, threaded=True)
