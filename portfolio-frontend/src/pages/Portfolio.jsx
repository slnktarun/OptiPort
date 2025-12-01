const res = await axios.post(
  `${API_BASE}/api/portfolio/analysis`,
  { portfolio: data },
  {
    headers: {
      Authorization: `Bearer ${token}`,
    },
  }
);
