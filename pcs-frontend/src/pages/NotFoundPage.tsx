import { Button, Result } from 'antd';
import { useNavigate } from 'react-router-dom';

/** 未知路由的 404 页（TODO-352）—— 替换 React Router 的默认开发者错误页。 */
export default function NotFoundPage(): JSX.Element {
  const navigate = useNavigate();
  return (
    <div data-testid="not-found-page">
      <Result
        status="404"
        title="404"
        subTitle="页面不存在或已被移除"
        extra={
          <Button type="primary" onClick={() => navigate('/')}>
            返回首页
          </Button>
        }
      />
    </div>
  );
}
