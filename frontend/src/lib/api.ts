import axios, { type AxiosInstance, type AxiosRequestConfig } from "axios";
import { ENV_CONFIG } from "./env";
import { createId as cuid } from "@paralleldrive/cuid2"

class ApiClient {
    private BASE_URL =
        ENV_CONFIG.API_URL;
    private UID: string;
    private api: AxiosInstance;
    constructor() {
        this.api = axios.create({
            baseURL: this.BASE_URL,
        });

        const uuid = localStorage.getItem("uid")
        if (uuid) {
            this.UID = uuid
        } else {
            this.UID = cuid()
            localStorage.setItem("uid", this.UID)
        }

        this.api.interceptors.request.use((config) => {
            config.headers.uid = this.UID;
            return config;
        });
    }

    public async get<T>(
        url: string,
        data?: unknown,
        config?: AxiosRequestConfig,
    ): Promise<T> {
        const response = await this.api.get<T>(url, { data: data, ...config });
        return response.data;
    }

    public async post<T>(
        url: string,
        data?: unknown,
        config?: AxiosRequestConfig,
    ): Promise<T> {
        const response = await this.api.post<T>(url, data, config);
        return response.data;
    }

    public async put<T>(
        url: string,
        data?: unknown,
        config?: AxiosRequestConfig,
    ): Promise<T> {
        const response = await this.api.put<T>(url, { data: data, ...config });
        return response.data;
    }

    public async delete<T>(
        url: string,
        data: unknown,
        config?: AxiosRequestConfig,
    ): Promise<T> {
        const response = await this.api.delete<T>(url, { data: data, ...config });
        return response.data;
    }
}

const api = new ApiClient();

export default api;