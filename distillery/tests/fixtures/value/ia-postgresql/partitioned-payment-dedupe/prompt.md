cardpay webhook retries are creating duplicate payments. add a unique constraint on payments(provider, provider_ref) and switch the insert to ON CONFLICT DO NOTHING. migration + code change please
