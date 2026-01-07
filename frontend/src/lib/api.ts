import axios, { type AxiosInstance, type AxiosRequestConfig } from "axios";
import { ENV_CONFIG } from "./env";

class ApiClient {
    private BASE_URL =
        ENV_CONFIG.API_URL;
    private api: AxiosInstance;
    constructor() {
        this.api = axios.create({
            baseURL: this.BASE_URL,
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