# DLsite × FANZA 価格比較

1. このフォルダをGitHubリポジトリにして、Settings > Pages で公開(main / root)
2. Settings > Secrets > Actions に `DMM_API_ID` と `DMM_AFFILIATE_ID` を登録(DMMアフィリエイトで取得)
3. `works.json` に比較したい作品を追加(DLsiteの作品ID `RJ…` と FANZA同人のcid `d_…`)
4. Actions タブで update-prices を手動実行 → data.json が生成され、以後は毎日0:00 JSTに更新

※ GitHub Actionsのcronは混雑時に数分〜数十分遅れることがあります。
