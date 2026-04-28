import { useState } from "react";
import axios from "axios";

const Feed = () => {
  const [searchedText, setSearchedText] = useState("");
  const [searchEx, setSearchEx] = useState(false);
  const [isFakeNews, setIsFakeNews] = useState("");
  const [reason, setReason] = useState("");
  const [isLoading, setIsLoading] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setIsLoading(true);
    setIsFakeNews("");
    setReason("");
    setSearchEx(true);

    try {
      const API_URL = import.meta.env.VITE_API_URL || "http://127.0.0.1:5000";
      const response = await axios.post(`${API_URL}/predict`, {
        news: searchedText,
      });

      // Extract the prediction using the correct key from the backend
      const prediction = response.data["LLM Prediction"] || response.data.prediction;
      const extractedReason = response.data["Reason"] || response.data.reason;
      console.log("Backend Prediction:", prediction);

      // Update the state based on the prediction
      setIsFakeNews(prediction === "Fake News");
      setReason(extractedReason);
    } catch (error) {
      console.error("Error:", error);
      setIsFakeNews("Error");
      setReason("Failed to fetch analysis from the server.");
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <>
      <section className="feed">
        <form className="relative w-full flex-center " onSubmit={handleSubmit}>
          <input
            type="text"
            placeholder="Test news here..."
            value={searchedText}
            onChange={(e) => {
              setSearchedText(e.target.value);
              setSearchEx(false);
            }}
            required
            className={`search_input peer ${searchEx ? "search_executed" : ""}`}
          />
        </form>
        {isLoading && (
          <div className="mt-5 p-4 text-center text-lg font-semibold text-gray-700 bg-white/20 rounded-md">
            Analyzing news, please wait...
          </div>
        )}
        {searchEx && !isLoading && isFakeNews !== "" && (
          <div className="result flex flex-col gap-3 mt-5 p-4 bg-white/20 rounded-md">
            <p className="text-xl"><strong>Verdict:</strong> {isFakeNews === "Error" ? "Error" : isFakeNews ? "Fake News" : "True News"}</p>
            {reason && <p className="text-md text-gray-800"><strong>Reason:</strong> {reason}</p>}
          </div>
        )}
      </section>
    </>
  );
};

export default Feed;
