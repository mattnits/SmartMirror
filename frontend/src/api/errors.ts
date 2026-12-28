export class ApiError extends Error {
    public readonly status: number;

    constructor(status: number) {
        super(`HTTP error: ${status}`);
        this.status = status;
    }
}
