import axios from "axios";


const axiosInstance = axios.create({
  baseURL: "http://localhost:5003",
  withCredentials: true, // Used for sending cookies (JWT and CSRF)
});


function getCookie(name) {
  const match = document.cookie.match(new RegExp('(^| )' + name + '=([^;]+)'));
  console.log(document.cookie)
  console.log(match);
  if (match) return match[2];
  return null;
}

let csrfToken = null;
axiosInstance.interceptors.request.use(
  async (config) => {
    const method = config.method.toUpperCase();

    if (method !== "GET") {
      console.log(csrfToken);
      try {
        csrfToken = getCookie("csrf_access_token"); 
        if (!csrfToken) throw new Error("CSRF token not found");
        config.headers["X-CSRF-TOKEN"] = csrfToken;
      } catch (err) {
        return Promise.reject(err.message);
      }
    }

    return config;
  },
  (error) => Promise.reject(error)
);

export default axiosInstance;
