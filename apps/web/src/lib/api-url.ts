const NEST_API_URL = import.meta.env.VITE_API_URL;
const PYTHON_API_URL = import.meta.env.VITE_API_PY_URL;

// Routes already moved to the Python API; everything else stays on NestJS.
const PYTHON_ROUTES: RegExp[] = [
  /^\/me$/,
  /^\/data-room$/,
  /^\/nodes$/,
  /^\/nodes\/[^/]+\/breadcrumb$/,
  /^\/nodes\/child-stats$/,
  /^\/nodes\/[^/]+\/subtree-stats$/,
  /^\/folders$/,
];

export function getApiUrl(path: string): string {
  const pathname = path.split("?")[0];
  const isOnPython = PYTHON_ROUTES.some((route) => route.test(pathname));
  return `${isOnPython ? PYTHON_API_URL : NEST_API_URL}${path}`;
}
