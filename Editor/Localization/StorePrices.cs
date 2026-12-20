namespace Horcrux.Editor.Localization
{
    /// <summary>
    /// Giá như store trả về ở nhiều nước. Giá chỉ có lúc chạy, nên không câu nào trong bảng dịch cho thấy font thiếu ký hiệu tiền
    /// hay nút không đủ rộng.
    /// </summary>
    public static class StorePrices
    {
        public const string CurrencySigns = "$€£¥₩₫₽₺₹₴₸₼₾₮₪₱₦₡₲₵₭฿";

        /// <summary>Giá đầu là mốc so cỡ chữ. Có giá dài, ký hiệu đứng trước và sau số, khoảng trắng hẹp giữa số.</summary>
        public static readonly string[] Samples =
        {
            "$1.99", "1,99 €", "£1.99", "R$ 10,90", "199,00 ₽", "₩2,900", "¥300", "49.000 ₫", "₫1.290.000",
            "₺69,99", "₹1,79,900.00", "7,99 zł", "79,99 ₴", "₸ 1 290", "₪7.90", "₱119.00", "₦2,900.00", "฿69.00",
            "49,90 Kč", "3,49 ₼", "5,49 ₾", "1 290,00 ₽", "AED 7.99", "₲15.000"
        };
    }
}
