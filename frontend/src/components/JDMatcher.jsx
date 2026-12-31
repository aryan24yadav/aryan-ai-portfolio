import { useState } from "react";

import { API_URL } from "../config";

const MAX_FILE_SIZE = 5 * 1024 * 1024;

function JDMatcher() {
  const [jobDescription, setJobDescription] = useState("");
  const [resumeFile, setResumeFile] = useState(null);

  const [report, setReport] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  // Handle PDF selection
  function handleFileChange(event) {
    const file = event.target.files?.[0];

    if (!file) return;

    setError("");
    setReport(null);

    if (!file.name.toLowerCase().endsWith(".pdf")) {
      setError("Please select a PDF file.");
      event.target.value = "";
      return;
    }

    if (file.size > MAX_FILE_SIZE) {
      setError("PDF size cannot exceed 5 MB.");
      event.target.value = "";
      return;
    }

    if (file.size === 0) {
      setError("Selected PDF is empty.");
      event.target.value = "";
      return;
    }

    setResumeFile(file);
  }

  // Remove selected PDF
  function handleRemoveFile() {
    setResumeFile(null);

    const fileInput = document.getElementById("resume-upload");

    if (fileInput) {
      fileInput.value = "";
    }
  }

  // Analyze JD with or without PDF
  async function handleAnalyze(event) {
    event.preventDefault();

    const trimmedJD = jobDescription.trim();

    if (trimmedJD.length < 20) {
      setError("Please enter a valid job description.");
      return;
    }

    setLoading(true);
    setError("");
    setReport(null);

    try {
      let response;

      if (resumeFile) {
        // PDF upload: multipart/form-data
        const formData = new FormData();

        formData.append("job_description", trimmedJD);
        formData.append("resume", resumeFile);

        response = await fetch(`${API_URL}/match-resume`, {
          method: "POST",
          body: formData,
        });
      } else {
        // Existing candidate.json-based matching
        response = await fetch(`${API_URL}/match-jd`, {
          method: "POST",

          headers: {
            "Content-Type": "application/json",
          },

          body: JSON.stringify({
            job_description: trimmedJD,
          }),
        });
      }

      const data = await response.json();

      if (!response.ok) {
        throw new Error(
          typeof data.detail === "string"
            ? data.detail
            : "Failed to analyze job description.",
        );
      }

      setReport(data);
    } catch (error) {
      console.error("JD Matching Error:", error);
      setError(error.message || "Something went wrong.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="jd-container">
      <div className="jd-heading">
        <h2>AI Resume & Job Matcher</h2>

        <p>
          Upload a resume or use Aryan's portfolio profile to evaluate
          compatibility with a job description.
        </p>
      </div>

      <form className="jd-form" onSubmit={handleAnalyze}>
        {/* Job Description */}
        <label htmlFor="job-description">Job Description</label>

        <textarea
          id="job-description"
          value={jobDescription}
          onChange={(event) => {
            setJobDescription(event.target.value);
            setReport(null);
          }}
          placeholder="Paste the complete job description here..."
          rows={10}
          minLength={20}
          maxLength={20000}
          required
          disabled={loading}
        />

        <div className="jd-character-count">
          {jobDescription.length}/20000 characters
        </div>

        {/* Resume Upload */}
        <div className="resume-upload-section">
          <label htmlFor="resume-upload">
            Resume PDF
            <span className="optional-label"> (Optional)</span>
          </label>

          <input
            id="resume-upload"
            type="file"
            accept=".pdf,application/pdf"
            onChange={handleFileChange}
            disabled={loading}
          />

          <p className="upload-hint">
            PDF only. Maximum file size: 5 MB. Leave empty to use Aryan's
            portfolio profile.
          </p>

          {resumeFile && (
            <div className="selected-file">
              <div className="file-information">
                <span className="pdf-icon">PDF</span>

                <div>
                  <strong>{resumeFile.name}</strong>

                  <p>{(resumeFile.size / (1024 * 1024)).toFixed(2)} MB</p>
                </div>
              </div>

              <button
                type="button"
                className="remove-file-button"
                onClick={handleRemoveFile}
                disabled={loading}
              >
                Remove
              </button>
            </div>
          )}
        </div>

        <div className="jd-form-footer">
          <span>
            {resumeFile
              ? "Uploaded resume will be analyzed"
              : "Using Aryan's profile"}
          </span>

          <button
            type="submit"
            disabled={loading || jobDescription.trim().length < 20}
          >
            {loading ? "Analyzing..." : "Analyze JD"}
          </button>
        </div>
      </form>

      {/* Error */}
      {error && <div className="jd-error">{error}</div>}

      {/* Loading */}
      {loading && (
        <div className="jd-loading">
          Analyzing candidate information against job requirements...
        </div>
      )}

      {/* Report */}
      {report && (
        <div className="jd-report">
          <h2>Job Compatibility Report</h2>

          <div className="score-card">
            <div className="score-value">
              <span>{report.match_percentage}%</span>
              <small>Estimated Match</small>
            </div>

            <div className="score-details">
              <h3>{report.match_level}</h3>

              <div className="score-track">
                <div
                  className="score-fill"
                  style={{
                    width: `${report.match_percentage}%`,
                  }}
                />
              </div>

              <p>{report.summary}</p>
            </div>
          </div>

          <div className="report-grid">
            <section className="report-section">
              <h3>Matching Requirements</h3>

              {report.matched_requirements.length > 0 ? (
                <ul>
                  {report.matched_requirements.map((item, index) => (
                    <li key={index}>{item}</li>
                  ))}
                </ul>
              ) : (
                <p>No matching requirements identified.</p>
              )}
            </section>

            <section className="report-section">
              <h3>Requirements Not Evidenced</h3>

              {report.not_evidenced_requirements.length > 0 ? (
                <ul>
                  {report.not_evidenced_requirements.map((item, index) => (
                    <li key={index}>{item}</li>
                  ))}
                </ul>
              ) : (
                <p>No missing evidence identified.</p>
              )}
            </section>

            <section className="report-section">
              <h3>Relevant Projects</h3>

              {report.relevant_projects.length > 0 ? (
                report.relevant_projects.map((project, index) => (
                  <div className="project-result" key={index}>
                    <strong>{project.project_name}</strong>
                    <p>{project.relevance}</p>
                  </div>
                ))
              ) : (
                <p>No relevant projects identified.</p>
              )}
            </section>

            <section className="report-section">
              <h3>Candidate Strengths</h3>

              {report.strengths.length > 0 ? (
                <ul>
                  {report.strengths.map((item, index) => (
                    <li key={index}>{item}</li>
                  ))}
                </ul>
              ) : (
                <p>No strengths identified.</p>
              )}
            </section>

            <section className="report-section full-width">
              <h3>Improvement Suggestions</h3>

              {report.improvement_suggestions.length > 0 ? (
                <ul>
                  {report.improvement_suggestions.map((item, index) => (
                    <li key={index}>{item}</li>
                  ))}
                </ul>
              ) : (
                <p>No suggestions available.</p>
              )}
            </section>
          </div>

          <p className="jd-disclaimer">
            This is an AI-generated estimated compatibility score, not an
            official ATS score or hiring decision.
          </p>
        </div>
      )}
    </div>
  );
}

export default JDMatcher;
