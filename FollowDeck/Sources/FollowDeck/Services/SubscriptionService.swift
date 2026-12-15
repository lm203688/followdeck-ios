//
//  SubscriptionService.swift
//  FollowDeck
//
//  StoreKit 2 subscription layer. The protocol keeps the UI and the entitlement
//  policy decoupled from Apple's StoreKit types; `StoreKitSubscriptionService` is
//  the production implementation backed by StoreKit 2. Purchase, restore and
//  transaction updates flow through this service; the app never handles card data.
//

import Foundation
import StoreKit

/// A store-facing subscription product, decoupled from the StoreKit Product type.
struct DisplayProduct: Identifiable, Equatable {
    /// The App Store Connect product ID.
    let id: String
    /// Localized display name.
    let name: String
    /// Localized price string (e.g. "$4.99").
    let priceDisplay: String
    /// Subscription period (e.g. "1 month", "1 year").
    let period: String
}

/// Abstraction over the StoreKit subscription backend, injectable for tests.
protocol SubscriptionServiceProtocol: AnyObject {
    /// Load the Pro products that are available in the store.
    func loadProducts() async throws -> [DisplayProduct]

    /// Purchase the product with the given ID; returns the active Pro product
    /// identifier set after the transaction finishes.
    func purchase(productID: String) async throws -> Set<String>

    /// Sync with the App Store and return the restored active Pro product set.
    func restorePurchases() async throws -> Set<String>

    /// The Pro product identifiers with a currently valid, non-revoked entitlement.
    func activeProductIDs() async -> Set<String>

    /// A stream that emits the active Pro product set whenever transactions update.
    func updates() -> AsyncStream<Set<String>>
}

/// Production StoreKit 2 implementation.
final class StoreKitSubscriptionService: SubscriptionServiceProtocol {

    func loadProducts() async throws -> [DisplayProduct] {
        let products = try await Product.products(for: ProductIDs.all)
        return products
            .sorted { $0.id < $1.id }
            .map { product in
                DisplayProduct(
                    id: product.id,
                    name: product.displayName,
                    priceDisplay: product.displayPrice,
                    // Period copy is derived from the deterministic catalog rules
                    // (see PaywallCatalog.period(for:)) rather than the localized
                    // StoreKit period format, so it stays stable off-device.
                    period: PaywallCatalog.period(for: product.id)
                )
            }
    }

    func purchase(productID: String) async throws -> Set<String> {
        // StoreKit 2 purchase is available on iOS and visionOS; only other
        // platforms fall through to the unsupported error below.
        #if os(iOS) || os(visionOS)
        let products = try await Product.products(for: [productID])
        guard let product = products.first(where: { $0.id == productID }) else {
            throw SubscriptionError.productNotFound
        }

        let result = try await product.purchase()
        switch result {
        case .success(let verification):
            guard let transaction = Self.verifiedTransaction(verification) else {
                throw SubscriptionError.unverifiedTransaction
            }
            await transaction.finish()
        case .userCancelled:
            throw SubscriptionError.userCancelled
        case .pending:
            throw SubscriptionError.pending
        @unknown default:
            throw SubscriptionError.unverifiedTransaction
        }

        return await activeProductIDs()
        #else
        // StoreKit direct purchase is unavailable on visionOS; surface a clear
        // unsupported error so the paywall can fall back to the free tier.
        throw SubscriptionError.unavailable
        #endif
    }

    func restorePurchases() async throws -> Set<String> {
        try await AppStore.sync()
        return await activeProductIDs()
    }

    func activeProductIDs() async -> Set<String> {
        var active: Set<String> = []
        for await result in Transaction.currentEntitlements {
            guard let transaction = Self.verifiedTransaction(result),
                  Self.isActive(transaction) else { continue }
            if ProductIDs.isProProduct(transaction.productID) {
                active.insert(transaction.productID)
            }
        }
        return active
    }

    func updates() -> AsyncStream<Set<String>> {
        AsyncStream { continuation in
            Task { [weak self] in
                guard let self else { continuation.finish(); return }
                for await result in Transaction.updates {
                    guard Self.verifiedTransaction(result) != nil else { continue }
                    let active = await self.activeProductIDs()
                    continuation.yield(active)
                }
                continuation.finish()
            }
        }
    }

    // MARK: - Private helpers

    private static func verifiedTransaction(_ result: VerificationResult<Transaction>) -> Transaction? {
        switch result {
        case .verified(let transaction): return transaction
        case .unverified: return nil
        }
    }

    private static func isActive(_ transaction: Transaction) -> Bool {
        guard transaction.revocationDate == nil, !transaction.isUpgraded else { return false }
        if let expirationDate = transaction.expirationDate {
            return expirationDate > Date()
        }
        return true
    }
}

/// Errors surfaced from the subscription flow.
enum SubscriptionError: Error, Equatable {
    case productNotFound
    case unverifiedTransaction
    case userCancelled
    case pending
    case unavailable
}

/// Offline subscription service used only for screenshots and SwiftUI previews.
/// Returns the two catalog Pro products with fixed display pricing; it never contacts
/// the App Store, StoreKit or a network session. The active entitlement stays free so
/// the paywall plan picker (rather than the active-Pro card) is what gets captured.
final class PreviewSubscriptionService: SubscriptionServiceProtocol {
    /// Fixed catalog products with the USD list prices shown on the paywall.
    static let previewProducts: [DisplayProduct] = [
        DisplayProduct(id: ProductIDs.monthly, name: "FollowDeck Pro Monthly",
                       priceDisplay: "$4.99", period: "1 month"),
        DisplayProduct(id: ProductIDs.yearly, name: "FollowDeck Pro Yearly",
                       priceDisplay: "$29.99", period: "1 year"),
    ]

    func loadProducts() async throws -> [DisplayProduct] { Self.previewProducts }

    func purchase(productID: String) async throws -> Set<String> { [] }

    func restorePurchases() async throws -> Set<String> { [] }

    func activeProductIDs() async -> Set<String> { [] }

    func updates() -> AsyncStream<Set<String>> {
        AsyncStream { $0.finish() }
    }
}
