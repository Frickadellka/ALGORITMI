import React, { useState, useRef, useEffect } from "react";
import axios from "axios";

const API_BASE = "http://localhost:8000";

const baseStatusStyle = {
  marginTop: "12px",
  padding: "8px",
  borderRadius: "4px",
  fontSize: "14px",
};

const styles = {
  container: {
    maxWidth: "2000px",
    margin: "0 auto",
    padding: "20px",
    fontFamily: "Arial, sans-serif",
    backgroundColor: "#121212",
    color: "#e0e0e0",
    minHeight: "100vh",
  },
  header: {
    textAlign: "center",
    marginBottom: "30px",
    padding: "20px 0",
    borderBottom: "1px solid #333",
  },
  headerTitle: {
    fontSize: "28px",
    fontWeight: "bold",
    color: "#64b5f6",
    margin: "0 0 10px",
  },
  headerSubtitle: {
    color: "#bbb",
    fontSize: "16px",
    maxWidth: "600px",
    margin: "0 auto",
  },
  card: {
    backgroundColor: "#1e1e1e",
    border: "1px solid #333",
    borderRadius: "8px",
    padding: "20px",
    marginBottom: "24px",
  },
  button: {
    padding: "10px 20px",
    backgroundColor: "#1976d2",
    color: "white",
    border: "none",
    borderRadius: "4px",
    cursor: "pointer",
    fontSize: "16px",
    fontWeight: "bold",
  },
  buttonDisabled: {
    padding: "10px 20px",
    backgroundColor: "#555",
    color: "#aaa",
    border: "none",
    borderRadius: "4px",
    cursor: "not-allowed",
    fontSize: "16px",
    fontWeight: "bold",
  },
  buttonSecondary: {
    padding: "6px 12px",
    backgroundColor: "#555",
    color: "#ccc",
    border: "none",
    borderRadius: "4px",
    cursor: "pointer",
    fontSize: "14px",
  },
  statusProcessing: {
    ...baseStatusStyle,
    backgroundColor: "#2c2c1e",
    color: "#e6c32a",
  },
  statusError: {
    ...baseStatusStyle,
    backgroundColor: "#3a1e1e",
    color: "#f44336",
  },
  imageGrid: {
    display: "grid",
    gridTemplateColumns: "repeat(auto-fit, minmax(250px, 1fr))",
    gap: "20px",
    marginTop: "20px",
  },
  imageContainer: {
    textAlign: "center",
  },
  image: {
    width: "100%",
    height: "auto",
    border: "1px solid #444",
    borderRadius: "4px",
  },
  imageLabel: {
    marginTop: "8px",
    fontSize: "14px",
    fontWeight: "bold",
    color: "#90caf9",
  },
  imageInfo: {
    fontSize: "12px",
    color: "#aaa",
    marginTop: "4px",
  },
  metrics: {
    marginTop: "24px",
    padding: "16px",
    backgroundColor: "#252525",
    borderRadius: "6px",
  },
  metricsTitle: {
    textAlign: "center",
    marginBottom: "12px",
    fontSize: "18px",
    color: "#81c784",
  },
  metricsGrid: {
    display: "grid",
    gridTemplateColumns: "repeat(auto-fit, minmax(120px, 1fr))",
    gap: "12px",
  },
  metricItem: {
    textAlign: "center",
    padding: "10px",
    backgroundColor: "#2a2a2a",
    borderRadius: "4px",
  },
  metricLabel: {
    fontSize: "12px",
    color: "#bbb",
    marginBottom: "4px",
  },
  metricValue: {
    fontSize: "18px",
    fontWeight: "bold",
    color: "white",
    fontFamily: "monospace",
  },
  table: {
    width: "100%",
    borderCollapse: "collapse",
    marginTop: "12px",
  },
  th: {
    textAlign: "left",
    padding: "10px 8px",
    borderBottom: "1px solid #444",
    fontSize: "13px",
    color: "#bbb",
  },
  td: {
    padding: "10px 8px",
    borderBottom: "1px solid #333",
    fontSize: "13px",
    color: "#ddd",
  },
  statusCompleted: {
    ...baseStatusStyle,
    backgroundColor: "#1b5e20",
    color: "#a5d6a7",
    display: "inline-block",
  },
  statusErrorBadge: {
    ...baseStatusStyle,
    backgroundColor: "#b71c1c",
    color: "#ffcdd2",
    display: "inline-block",
  },
  statusProcessingBadge: {
    ...baseStatusStyle,
    backgroundColor: "#f57f17",
    color: "#fff3e0",
    display: "inline-block",
  },
};

export default function App() {
  const [taskStatus, setTaskStatus] = useState(null);
  const [results, setResults] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [tasks, setTasks] = useState([]);
  const [threshold, setThreshold] = useState(70); // <-- НОВОЕ СОСТОЯНИЕ
  const fileInputRef = useRef(null);

  useEffect(() => {
    fetchTasks();
  }, []);

  const fetchTasks = async () => {
    try {
      const res = await axios.get(`${API_BASE}/tasks`);
      setTasks(res.data.tasks || []);
    } catch (err) {
      console.error("Failed to fetch tasks", err);
    }
  };

  const uploadAndProcess = async (file) => {
    if (!file || !file.type.startsWith("image/")) {
      alert("Пожалуйста, выберите файл изображения");
      return;
    }

    setLoading(true);
    setError(null);
    setResults(null);
    setTaskStatus("Загружаем файл...");

    try {
      const formData = new FormData();
      formData.append("file", file);
      formData.append("threshold", threshold); // <-- ПЕРЕДАЧА ПОРОГА

      const uploadRes = await axios.post(`${API_BASE}/upload`, formData, {
        headers: { "Content-Type": "multipart/form-data" },
      });
      const { task_id } = uploadRes.data;

      setTaskStatus("Начинаю обработку...");
      await axios.post(`${API_BASE}/process/${task_id}`);

      setTaskStatus("Обработка изображения...");
      let attempts = 0;
      const maxAttempts = 15;

      const poll = async () => {
        if (attempts >= maxAttempts) {
          setError("Время обработки");
          setLoading(false);
          setTaskStatus(null);
          return;
        }

        try {
          const res = await axios.get(`${API_BASE}/results/${task_id}`);
          const data = res.data;

          if (data.status === "completed") {
            setResults(data);
            setLoading(false);
            setTaskStatus(null);
            fetchTasks();
          } else if (data.status === "error") {
            setError("Сбой обработки на сервере");
            setLoading(false);
            setTaskStatus(null);
          } else {
            setTaskStatus(`Загрузка... (${attempts + 1}/${maxAttempts})`);
            attempts++;
            setTimeout(poll, 2000);
          }
        } catch (err) {
          setError("Не удалось проверить статус задачи");
          setLoading(false);
          setTaskStatus(null);
        }
      };

      poll();
    } catch (err) {
      console.error(err);
      setError("Server communication error");
      setLoading(false);
      setTaskStatus(null);
    }
  };

  const handleFileChange = (e) => {
    const file = e.target.files[0];
    if (file) uploadAndProcess(file);
  };

  const showResult = async (taskId) => {
    try {
      const res = await axios.get(`${API_BASE}/results/${taskId}`);
      if (res.data.status === "completed") {
        setResults(res.data);
        window.scrollTo({ top: 0, behavior: "smooth" });
      } else {
        alert(`Task not completed: ${res.data.status}`);
      }
    } catch (err) {
      alert("Failed to load result");
    }
  };

  const getStatusBadge = (status) => {
    if (status === "completed") {
      return <span style={styles.statusCompleted}>completed</span>;
    } else if (status === "error") {
      return <span style={styles.statusErrorBadge}>error</span>;
    } else {
      return <span style={styles.statusProcessingBadge}>{status}</span>;
    }
  };

  return (
    <div style={styles.container}>
      <div style={styles.header}>
        <h1 style={styles.headerTitle}>
          Обнаружение границ — Пользовательский интерфейс или OpenCV (Scharr)
        </h1>
        <p style={styles.headerSubtitle}>
          Загрузите изображение для определения краев, используя ручную
          реализацию и ссылку на OpenCV. Отрегулируйте порог для управления
          чувствительностью.
        </p>
      </div>

      {/* Загрузка изображения */}
      <div style={styles.card}>
        <h2 style={{ fontSize: "20px", marginBottom: "12px" }}>
          1. Добавьте изображение
        </h2>

        {/* Порог */}
        <div style={{ marginBottom: "16px" }}>
          <label
            style={{
              display: "block",
              marginBottom: "6px",
              fontSize: "14px",
              color: "#ccc",
            }}
          >
            Порог чувствительности к краям: <strong>{threshold}</strong>
          </label>
          <input
            type="range"
            min="10"
            max="150"
            value={threshold}
            onChange={(e) => setThreshold(Number(e.target.value))}
            disabled={loading}
            style={{ width: "100%" }}
          />
        </div>

        <input
          type="file"
          accept="image/*"
          onChange={handleFileChange}
          ref={fileInputRef}
          style={{ display: "none" }}
        />
        <button
          onClick={() => fileInputRef.current?.click()}
          style={loading ? styles.buttonDisabled : styles.button}
          disabled={loading}
        >
          {loading ? "Загрузка..." : "Выберите изображение"}
        </button>

        {taskStatus && <div style={styles.statusProcessing}>{taskStatus}</div>}
        {error && <div style={styles.statusError}>Error: {error}</div>}
      </div>

      {/* Results */}
      {results && (
        <div style={styles.card}>
          <h2
            style={{ fontSize: "22px", marginBottom: "16px", color: "#4caf50" }}
          >
            Обработка результатов (Порог: {threshold})
          </h2>

          <div style={styles.imageGrid}>
            <div style={styles.imageContainer}>
              <div style={styles.imageLabel}>Original</div>
              <img
                src={`${API_BASE}${results.original_image}`}
                alt="Original"
                style={styles.image}
              />
            </div>

            {results.results.map((res) => (
              <div key={res.algorithm_type} style={styles.imageContainer}>
                <div style={styles.imageLabel}>
                  {res.algorithm_type === "custom"
                    ? "Custom Scharr"
                    : "OpenCV Scharr"}
                </div>
                <img
                  src={`${API_BASE}${res.processed_image_path}`}
                  alt={res.algorithm_type}
                  style={styles.image}
                />
                <div style={styles.imageInfo}>
                  Время: {res.processing_time_ms} ms
                  <br />
                  Края: {res.edges_detected_count}
                </div>
              </div>
            ))}
          </div>

          {results.metrics && (
            <div style={styles.metrics}>
              <div style={styles.metricsTitle}>
                Показатели точности (пользовательские или OpenCV)
              </div>
              <div style={styles.metricsGrid}>
                {Object.entries(results.metrics).map(([key, value]) => (
                  <div key={key} style={styles.metricItem}>
                    <div style={styles.metricLabel}>{key}</div>
                    <div style={styles.metricValue}>{value.toFixed(4)}</div>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      )}

      {/* Task History */}
      <div style={styles.card}>
        <div
          style={{
            display: "flex",
            justifyContent: "space-between",
            alignItems: "center",
            marginBottom: "12px",
          }}
        >
          <h2 style={{ fontSize: "20px" }}>История</h2>
        </div>

        {tasks.length === 0 ? (
          <p style={{ color: "#888" }}>
            Задач пока нет. Для начала загрузите изображение.
          </p>
        ) : (
          <table style={styles.table}>
            <thead>
              <tr>
                <th style={styles.th}>Task ID (short)</th>
                <th style={styles.th}>Status</th>
                <th style={styles.th}>Time</th>
                <th style={styles.th}>Actions</th>
              </tr>
            </thead>
            <tbody>
              {tasks.slice(0, 10).map((task) => (
                <tr key={task.task_id}>
                  <td style={styles.td}>{task.task_id.substring(0, 8)}...</td>
                  <td style={styles.td}>{getStatusBadge(task.status)}</td>
                  <td style={styles.td}>
                    {task.created_at.replace("T", " ").substring(0, 19)}
                  </td>
                  <td style={styles.td}>
                    {task.status === "completed" && (
                      <button
                        onClick={() => showResult(task.task_id)}
                        style={{
                          ...styles.buttonSecondary,
                          backgroundColor: "#1976d2",
                        }}
                      >
                        Show
                      </button>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  );
}
