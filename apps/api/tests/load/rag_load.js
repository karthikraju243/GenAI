import http from "k6/http";
import { check, sleep } from "k6";

export const options = {
  vus: 10,
  duration: "60s",
};

const baseUrl = __ENV.BASE_URL || "http://localhost:8000";

export default function () {
  const res = http.get(`${baseUrl}/health`);
  check(res, {
    "status 200": (r) => r.status === 200,
  });
  sleep(1);
}